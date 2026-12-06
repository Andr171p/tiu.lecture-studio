from pathlib import Path
import logging
import shutil
import uuid

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from authoring.author import run_author_lecture
from config import Settings
from infra.embeddings.client import HashEmbeddingModel, OpenAICompatibleEmbeddingModel
from infra.llm.client import OpenAICompatibleLanguageModel, StubLanguageModel
from infra.media_ssh.runner import LocalDockerMediaConfig, SshMediaConfig, SshMediaRunner
from infra.storage.local import LocalStorage
from jobs.commands import update_job_progress
from jobs.dtos import JobEventDTO
from jobs.events import JobEventHub
from knowledge.analyze import run_analyze_course
from production.produce import run_produce_video

logger = logging.getLogger(__name__)


def _build_media_runner(settings: Settings) -> SshMediaRunner:
    mode = (settings.media_mode or "auto").lower()
    docker_sock = Path("/var/run/docker.sock")
    compose_dir = settings.media_compose_dir
    # MEDIA_COMPOSE_DIR is the host path, also bind-mounted into the API container at the same path.
    host_compose_file = compose_dir / "docker-compose.yml" if str(compose_dir).strip() else Path()
    local_ok = (
        mode in {"auto", "local"}
        and docker_sock.exists()
        and bool(shutil.which("docker"))
        and bool(str(compose_dir).strip())
        and host_compose_file.is_file()
        and settings.ls_media_work_dir.is_dir()
    )
    if mode in {"auto", "local"} and not local_ok:
        logger.warning(
            "local media unavailable (sock=%s docker=%s host_compose_dir=%s compose_file=%s work=%s)",
            docker_sock.exists(),
            bool(shutil.which("docker")),
            compose_dir,
            host_compose_file,
            settings.ls_media_work_dir,
        )
    local_config = (
        LocalDockerMediaConfig(
            compose_dir=compose_dir,
            media_work_dir=settings.ls_media_work_dir,
        )
        if local_ok
        else None
    )
    ssh_config = None
    if mode in {"auto", "ssh"} and settings.ssh_host:
        ssh_config = SshMediaConfig(
            host=settings.ssh_host,
            user=settings.ssh_user,
            port=settings.ssh_port,
            key_path=settings.ssh_key_path,
            compose_dir=settings.ssh_compose_dir,
            media_work_dir=settings.ssh_media_work_dir,
        )
    if mode == "local":
        ssh_config = None
    if mode == "ssh":
        local_config = None
    if mode == "stub":
        local_config = None
        ssh_config = None
    return SshMediaRunner(
        config=ssh_config,
        local_config=local_config,
        local_work_dir=settings.storage_root / "media_work",
    )


async def _publish(hub: JobEventHub, job_id: uuid.UUID, **fields) -> None:
    await hub.publish(JobEventDTO(job_id=job_id, **fields))


async def execute_analyze_course(*, settings: Settings, hub: JobEventHub, job_id: uuid.UUID, project_id: uuid.UUID) -> None:
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    storage = LocalStorage(settings.storage_root)
    embeddings = (
        OpenAICompatibleEmbeddingModel(
            base_url=settings.ollama_base_url,
            api_key=settings.models_api_key,
            model=settings.embedding_model,
        )
        if settings.models_api_key
        else HashEmbeddingModel()
    )
    llm: OpenAICompatibleLanguageModel | StubLanguageModel = (
        OpenAICompatibleLanguageModel(
            base_url=settings.ollama_base_url,
            api_key=settings.models_api_key,
            model=settings.llm_model,
        )
        if settings.models_api_key
        else StubLanguageModel()
    )
    async with session_factory() as session, session.begin():
        await update_job_progress(session=session, job_id=job_id, status="running", progress=5, message="Parsing documents")
    await _publish(hub, job_id, status="running", progress=5, message="Parsing documents", error=None)
    async with session_factory() as session, session.begin():
        await update_job_progress(session=session, job_id=job_id, progress=35, message="Scoring blocks")
        await run_analyze_course(
            session=session,
            project_id=project_id,
            storage=storage,
            embeddings=embeddings,
            llm=llm,
        )
        await update_job_progress(session=session, job_id=job_id, status="completed", progress=100, message="Analysis complete")
    await _publish(hub, job_id, status="completed", progress=100, message="Analysis complete", error=None)
    await engine.dispose()


async def execute_author_lecture(*, settings: Settings, hub: JobEventHub, job_id: uuid.UUID, project_id: uuid.UUID) -> None:
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    storage = LocalStorage(settings.storage_root)
    llm: OpenAICompatibleLanguageModel | StubLanguageModel = (
        OpenAICompatibleLanguageModel(
            base_url=settings.ollama_base_url,
            api_key=settings.models_api_key,
            model=settings.llm_model,
        )
        if settings.models_api_key
        else StubLanguageModel()
    )
    async with session_factory() as session, session.begin():
        await update_job_progress(session=session, job_id=job_id, status="running", progress=10, message="Authoring lecture")
        await run_author_lecture(session=session, project_id=project_id, storage=storage, llm=llm)
        await update_job_progress(session=session, job_id=job_id, status="completed", progress=100, message="Authoring complete")
    await _publish(hub, job_id, status="completed", progress=100, message="Authoring complete", error=None)
    await engine.dispose()


async def execute_produce_video(*, settings: Settings, hub: JobEventHub, job_id: uuid.UUID, project_id: uuid.UUID) -> None:
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    storage = LocalStorage(settings.storage_root)
    media_runner = _build_media_runner(settings)

    # Commit "running" immediately — produce can take many minutes of media work.
    async with session_factory() as session, session.begin():
        await update_job_progress(
            session=session,
            job_id=job_id,
            status="running",
            progress=5,
            message=f"Producing media ({media_runner.mode})",
        )
    await _publish(hub, job_id, status="running", progress=5, message=f"Producing media ({media_runner.mode})", error=None)

    async def on_progress(percent: int, message: str) -> None:
        async with session_factory() as session, session.begin():
            await update_job_progress(
                session=session,
                job_id=job_id,
                status="running",
                progress=percent,
                message=message,
            )
        await _publish(hub, job_id, status="running", progress=percent, message=message, error=None)

    async with session_factory() as session, session.begin():
        await run_produce_video(
            session=session,
            project_id=project_id,
            storage=storage,
            media_runner=media_runner,
            on_progress=on_progress,
        )
        await update_job_progress(
            session=session,
            job_id=job_id,
            status="completed",
            progress=100,
            message="Production complete",
        )
    await _publish(hub, job_id, status="completed", progress=100, message="Production complete", error=None)
    await engine.dispose()


def register_workflow_tasks(broker, settings: Settings, hub: JobEventHub):
    @broker.task(task_name="analyze_course")
    async def analyze_course_task(job_id: str, project_id: str) -> None:
        await execute_analyze_course(
            settings=settings,
            hub=hub,
            job_id=uuid.UUID(job_id),
            project_id=uuid.UUID(project_id),
        )

    @broker.task(task_name="author_lecture")
    async def author_lecture_task(job_id: str, project_id: str) -> None:
        await execute_author_lecture(
            settings=settings,
            hub=hub,
            job_id=uuid.UUID(job_id),
            project_id=uuid.UUID(project_id),
        )

    @broker.task(task_name="produce_video")
    async def produce_video_task(job_id: str, project_id: str) -> None:
        await execute_produce_video(
            settings=settings,
            hub=hub,
            job_id=uuid.UUID(job_id),
            project_id=uuid.UUID(project_id),
        )

    return analyze_course_task, author_lecture_task, produce_video_task
