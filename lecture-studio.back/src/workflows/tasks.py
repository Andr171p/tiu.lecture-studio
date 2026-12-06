import uuid

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from authoring.author import run_author_lecture
from config import Settings
from infra.embeddings.client import HashEmbeddingModel, OpenAICompatibleEmbeddingModel
from infra.llm.client import OpenAICompatibleLanguageModel, StubLanguageModel
from infra.media_ssh.runner import SshMediaConfig, SshMediaRunner
from infra.storage.local import LocalStorage
from jobs.commands import update_job_progress
from jobs.dtos import JobEventDTO
from jobs.events import JobEventHub
from knowledge.analyze import run_analyze_course
from production.produce import run_produce_video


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
    media_config = None
    if settings.ssh_host:
        media_config = SshMediaConfig(
            host=settings.ssh_host,
            user=settings.ssh_user,
            port=settings.ssh_port,
            key_path=settings.ssh_key_path,
            compose_dir=settings.ssh_compose_dir,
            media_work_dir=settings.ssh_media_work_dir,
        )
    media_runner = SshMediaRunner(config=media_config, local_work_dir=settings.storage_root / "media_work")
    async with session_factory() as session, session.begin():
        await update_job_progress(session=session, job_id=job_id, status="running", progress=15, message="Producing media")
        await run_produce_video(session=session, project_id=project_id, storage=storage, media_runner=media_runner)
        await update_job_progress(session=session, job_id=job_id, status="completed", progress=100, message="Production complete")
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
