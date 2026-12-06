from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Request, status

from auth.dependencies import CurrentUser
from common.api_model import ApiModel
from infra.database.deps import DbSession
from jobs import commands as job_commands
from jobs.dtos import JobDTO, JobEventDTO
from jobs.events import JobEventHub
from projects import commands as project_commands
from workflows.tasks import execute_analyze_course, execute_author_lecture, execute_produce_video

router = APIRouter(prefix="/projects", tags=["workflows"])


class StartWorkflowResponse(ApiModel):
    job_id: UUID


@router.post("/{project_id}/workflows/analyze", response_model=StartWorkflowResponse, status_code=status.HTTP_202_ACCEPTED)
async def start_analyze(
    project_id: UUID,
    user: CurrentUser,
    session: DbSession,
    request: Request,
    background_tasks: BackgroundTasks,
) -> StartWorkflowResponse:
    settings = request.app.state.settings
    hub = request.app.state.job_events
    tasks = request.app.state.workflow_tasks
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        job = await job_commands.create_job(
            session=session,
            project_id=project_id,
            workflow_type="analyze_course",
            idempotency_key=f"analyze:{project_id}",
        )
        job_id = job.id
    await _dispatch(background_tasks, tasks.get("analyze_course"), execute_analyze_course, settings, hub, job_id, project_id)
    return StartWorkflowResponse(job_id=job_id)


@router.post("/{project_id}/workflows/author", response_model=StartWorkflowResponse, status_code=status.HTTP_202_ACCEPTED)
async def start_author(
    project_id: UUID,
    user: CurrentUser,
    session: DbSession,
    request: Request,
    background_tasks: BackgroundTasks,
) -> StartWorkflowResponse:
    settings = request.app.state.settings
    hub = request.app.state.job_events
    tasks = request.app.state.workflow_tasks
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        job = await job_commands.create_job(
            session=session,
            project_id=project_id,
            workflow_type="author_lecture",
            idempotency_key=f"author:{project_id}",
        )
        job_id = job.id
    await _dispatch(background_tasks, tasks.get("author_lecture"), execute_author_lecture, settings, hub, job_id, project_id)
    return StartWorkflowResponse(job_id=job_id)


@router.post("/{project_id}/workflows/produce", response_model=StartWorkflowResponse, status_code=status.HTTP_202_ACCEPTED)
async def start_produce(
    project_id: UUID,
    user: CurrentUser,
    session: DbSession,
    request: Request,
    background_tasks: BackgroundTasks,
) -> StartWorkflowResponse:
    settings = request.app.state.settings
    hub = request.app.state.job_events
    tasks = request.app.state.workflow_tasks
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        job = await job_commands.create_job(
            session=session,
            project_id=project_id,
            workflow_type="produce_video",
            idempotency_key=f"produce:{project_id}",
        )
        job_id = job.id
    await _dispatch(background_tasks, tasks.get("produce_video"), execute_produce_video, settings, hub, job_id, project_id)
    return StartWorkflowResponse(job_id=job_id)


@router.get("/{project_id}/jobs", response_model=list[JobDTO])
async def list_project_jobs(project_id: UUID, user: CurrentUser, session: DbSession) -> list[JobDTO]:
    from sqlalchemy import select

    from infra.database.models import JobRow

    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        rows = (await session.scalars(select(JobRow).where(JobRow.project_id == project_id))).all()
        return [job_commands.job_to_dto(row) for row in rows]


async def _run_workflow_safe(fallback, *, settings, hub: JobEventHub, job_id, project_id) -> None:
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    try:
        await fallback(settings=settings, hub=hub, job_id=job_id, project_id=project_id)
    except Exception as exc:  # noqa: BLE001 — surface failure on the durable job row
        engine = create_async_engine(settings.database_url, pool_pre_ping=True)
        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with session_factory() as session, session.begin():
                await job_commands.update_job_progress(
                    session=session,
                    job_id=job_id,
                    status="failed",
                    message="Workflow failed",
                    error=str(exc)[:2000],
                )
            await hub.publish(
                JobEventDTO(
                    job_id=job_id,
                    status="failed",
                    progress=0,
                    message="Workflow failed",
                    error=str(exc)[:2000],
                )
            )
        finally:
            await engine.dispose()


async def _dispatch(background_tasks, taskiq_task, fallback, settings, hub, job_id, project_id) -> None:
    _ = taskiq_task
    # In-process execution: MVP has no separate TaskIQ worker container yet.
    background_tasks.add_task(
        _run_workflow_safe,
        fallback,
        settings=settings,
        hub=hub,
        job_id=job_id,
        project_id=project_id,
    )
