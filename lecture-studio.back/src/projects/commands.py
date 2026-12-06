import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from auth.dtos import AuthUser
from common.exceptions import NotFoundError
from common.permissions import ensure_project_owner
from infra.database.models import DocumentRow, ProjectRow
from infra.storage.local import LocalStorage
from projects.dtos import CreateProjectDTO, ProjectDTO, ProjectSettingsDTO, UpdateProjectDTO


def project_to_dto(row: ProjectRow) -> ProjectDTO:
    settings_raw = row.settings or {}
    settings = ProjectSettingsDTO.model_validate(settings_raw)
    return ProjectDTO(
        id=row.id,
        title=row.title,
        description=row.description,
        settings=settings,
        analysis_approved=row.analysis_approved,
        authoring_approved=row.authoring_approved,
        portrait_uploaded=bool(row.portrait_path),
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


async def create_project(
    data: CreateProjectDTO,
    *,
    auth: AuthUser,
    session: AsyncSession,
) -> ProjectDTO:
    settings = (data.settings or ProjectSettingsDTO()).model_dump()
    row = ProjectRow(owner_id=auth.user.id, title=data.title, description=data.description, settings=settings)
    session.add(row)
    await session.flush()
    await session.refresh(row)
    return project_to_dto(row)


async def list_projects(*, auth: AuthUser, session: AsyncSession) -> list[ProjectDTO]:
    query = select(ProjectRow).where(ProjectRow.owner_id == auth.user.id).order_by(ProjectRow.updated_at.desc())
    if auth.is_admin:
        query = select(ProjectRow).order_by(ProjectRow.updated_at.desc())
    rows = (await session.scalars(query)).all()
    return [project_to_dto(row) for row in rows]


async def get_project_or_raise(
    project_id: uuid.UUID,
    *,
    auth: AuthUser,
    session: AsyncSession,
) -> ProjectRow:
    row = await session.get(ProjectRow, project_id)
    if row is None:
        raise NotFoundError("Project not found")
    ensure_project_owner(auth=auth, owner_id=row.owner_id)
    return row


async def get_project(
    project_id: uuid.UUID,
    *,
    auth: AuthUser,
    session: AsyncSession,
) -> ProjectDTO:
    row = await get_project_or_raise(project_id, auth=auth, session=session)
    return project_to_dto(row)


async def update_project(
    project_id: uuid.UUID,
    data: UpdateProjectDTO,
    *,
    auth: AuthUser,
    session: AsyncSession,
) -> ProjectDTO:
    row = await get_project_or_raise(project_id, auth=auth, session=session)
    if data.title is not None:
        row.title = data.title
    if data.description is not None:
        row.description = data.description
    if data.settings is not None:
        row.settings = data.settings.model_dump()
    await session.flush()
    await session.refresh(row)
    return project_to_dto(row)


async def delete_project(
    project_id: uuid.UUID,
    *,
    auth: AuthUser,
    session: AsyncSession,
    storage: LocalStorage,
) -> None:
    row = await get_project_or_raise(project_id, auth=auth, session=session)
    await session.execute(delete(ProjectRow).where(ProjectRow.id == project_id))
    project_dir = storage.project_dir(project_id)
    if project_dir.exists():
        for child in project_dir.rglob("*"):
            if child.is_file():
                child.unlink(missing_ok=True)
    _ = storage
    _ = row


async def set_analysis_approval(
    project_id: uuid.UUID,
    *,
    approved: bool,
    auth: AuthUser,
    session: AsyncSession,
) -> ProjectDTO:
    row = await get_project_or_raise(project_id, auth=auth, session=session)
    row.analysis_approved = approved
    await session.flush()
    await session.refresh(row)
    return project_to_dto(row)


async def set_authoring_approval(
    project_id: uuid.UUID,
    *,
    approved: bool,
    auth: AuthUser,
    session: AsyncSession,
) -> ProjectDTO:
    row = await get_project_or_raise(project_id, auth=auth, session=session)
    row.authoring_approved = approved
    await session.flush()
    await session.refresh(row)
    return project_to_dto(row)


async def upload_document(
    project_id: uuid.UUID,
    *,
    filename: str,
    content_type: str,
    data: bytes,
    auth: AuthUser,
    session: AsyncSession,
    storage: LocalStorage,
) -> DocumentRow:
    await get_project_or_raise(project_id, auth=auth, session=session)
    path = storage.document_path(project_id, filename)
    storage_path = await storage.write_bytes(path, data)
    row = DocumentRow(
        project_id=project_id,
        filename=filename,
        content_type=content_type,
        storage_path=storage_path,
    )
    session.add(row)
    await session.flush()
    return row


async def upload_portrait(
    project_id: uuid.UUID,
    *,
    filename: str,
    data: bytes,
    auth: AuthUser,
    session: AsyncSession,
    storage: LocalStorage,
) -> ProjectRow:
    row = await get_project_or_raise(project_id, auth=auth, session=session)
    path = storage.portrait_path(project_id, filename)
    row.portrait_path = await storage.write_bytes(path, data)
    await session.flush()
    await session.refresh(row)
    return row
