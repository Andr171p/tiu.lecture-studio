import asyncio
from uuid import UUID

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from auth.dependencies import CurrentUser
from common.permissions import ensure_project_owner
from infra.database.deps import DbSession
from infra.database.models import ProjectRow
from jobs import commands
from jobs.dtos import JobDTO, JobEventDTO
from jobs.events import JobEventHub

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/{job_id}", response_model=JobDTO)
async def get_job_route(job_id: UUID, user: CurrentUser, session: DbSession) -> JobDTO:
    async with session.begin():
        job = await commands.get_job_or_raise(session, job_id)
        project = await session.get(ProjectRow, job.project_id)
        if project is not None:
            ensure_project_owner(auth=user, owner_id=project.owner_id)
        return commands.job_to_dto(job)


@router.get("/{job_id}/events")
async def job_events_route(job_id: UUID, user: CurrentUser, session: DbSession, request: Request) -> StreamingResponse:
    hub: JobEventHub = request.app.state.job_events

    async with session.begin():
        job = await commands.get_job_or_raise(session, job_id)
        project = await session.get(ProjectRow, job.project_id)
        if project is not None:
            ensure_project_owner(auth=user, owner_id=project.owner_id)
        snapshot = JobEventDTO(
            job_id=job.id,
            status=job.status,
            progress=job.progress,
            message=job.message,
            error=job.error,
        )

    queue = hub.subscribe(job_id)

    async def event_stream():
        yield hub.serialize_sse(snapshot)
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=30.0)
                except TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                yield hub.serialize_sse(event)
                if event.status in {"completed", "failed", "cancelled"}:
                    break
        finally:
            hub.unsubscribe(job_id, queue)

    return StreamingResponse(event_stream(), media_type="text/event-stream")
