import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.exceptions import NotFoundError
from infra.database.models import JobRow
from jobs.dtos import JobDTO


def job_to_dto(row: JobRow) -> JobDTO:
    return JobDTO(
        id=row.id,
        project_id=row.project_id,
        workflow_type=row.workflow_type,
        status=row.status,
        progress=row.progress,
        message=row.message,
        error=row.error,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


async def create_job(
    *,
    session: AsyncSession,
    project_id: uuid.UUID,
    workflow_type: str,
    idempotency_key: str | None = None,
) -> JobRow:
    if idempotency_key:
        existing = await session.scalar(select(JobRow).where(JobRow.idempotency_key == idempotency_key))
        if existing is not None and existing.status == "running":
            return existing
        if existing is not None:
            # Allow retry after pending/failed/completed; release unique key.
            existing.idempotency_key = f"{idempotency_key}:superseded:{existing.id}"
            if existing.status == "pending":
                existing.status = "cancelled"
                existing.message = "Superseded by a new run"
            await session.flush()
    row = JobRow(project_id=project_id, workflow_type=workflow_type, status="pending", idempotency_key=idempotency_key)
    session.add(row)
    await session.flush()
    return row


async def get_job_or_raise(session: AsyncSession, job_id: uuid.UUID) -> JobRow:
    row = await session.get(JobRow, job_id)
    if row is None:
        raise NotFoundError("Job not found")
    return row


async def update_job_progress(
    *,
    session: AsyncSession,
    job_id: uuid.UUID,
    status: str | None = None,
    progress: int | None = None,
    message: str | None = None,
    error: str | None = None,
) -> JobRow:
    row = await get_job_or_raise(session, job_id)
    if status is not None:
        row.status = status
    if progress is not None:
        row.progress = progress
    if message is not None:
        row.message = message
    if error is not None:
        row.error = error
    await session.flush()
    return row
