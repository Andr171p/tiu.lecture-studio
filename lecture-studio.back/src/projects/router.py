from typing import Annotated

from uuid import UUID

from fastapi import APIRouter, File, Request, UploadFile
from sqlalchemy import select

from auth.dependencies import CurrentUser
from infra.database.deps import DbSession
from infra.database.models import DocumentRow
from infra.storage.local import LocalStorage
from projects import commands
from projects.dtos import ApprovalDTO, CreateProjectDTO, DocumentDTO, ProjectDTO, UpdateProjectDTO

router = APIRouter(prefix="/projects", tags=["projects"])
UploadFileParam = Annotated[UploadFile, File()]


@router.post("", response_model=ProjectDTO, status_code=201)
async def create_project_route(data: CreateProjectDTO, user: CurrentUser, session: DbSession) -> ProjectDTO:
    async with session.begin():
        return await commands.create_project(data, auth=user, session=session)


@router.get("", response_model=list[ProjectDTO])
async def list_projects_route(user: CurrentUser, session: DbSession) -> list[ProjectDTO]:
    async with session.begin():
        return await commands.list_projects(auth=user, session=session)


@router.get("/{project_id}", response_model=ProjectDTO)
async def get_project_route(project_id: UUID, user: CurrentUser, session: DbSession) -> ProjectDTO:
    async with session.begin():
        return await commands.get_project(project_id, auth=user, session=session)


@router.patch("/{project_id}", response_model=ProjectDTO)
async def update_project_route(
    project_id: UUID,
    data: UpdateProjectDTO,
    user: CurrentUser,
    session: DbSession,
) -> ProjectDTO:
    async with session.begin():
        return await commands.update_project(project_id, data, auth=user, session=session)


@router.delete("/{project_id}", status_code=204)
async def delete_project_route(
    project_id: UUID,
    user: CurrentUser,
    session: DbSession,
    request: Request,
) -> None:
    storage: LocalStorage = request.app.state.storage
    async with session.begin():
        await commands.delete_project(project_id, auth=user, session=session, storage=storage)


@router.get("/{project_id}/documents", response_model=list[DocumentDTO])
async def list_documents_route(project_id: UUID, user: CurrentUser, session: DbSession) -> list[DocumentDTO]:
    async with session.begin():
        await commands.get_project_or_raise(project_id, auth=user, session=session)
        rows = (
            await session.scalars(select(DocumentRow).where(DocumentRow.project_id == project_id))
        ).all()
        return [
            DocumentDTO(id=row.id, filename=row.filename, content_type=row.content_type, created_at=row.created_at)
            for row in rows
        ]


@router.post("/{project_id}/documents", response_model=DocumentDTO, status_code=201)
async def upload_document_route(
    project_id: UUID,
    user: CurrentUser,
    session: DbSession,
    request: Request,
    file: UploadFileParam,
) -> DocumentDTO:
    storage: LocalStorage = request.app.state.storage
    payload = await file.read()
    async with session.begin():
        row = await commands.upload_document(
            project_id,
            filename=file.filename or "upload.bin",
            content_type=file.content_type or "application/octet-stream",
            data=payload,
            auth=user,
            session=session,
            storage=storage,
        )
        return DocumentDTO(
            id=row.id,
            filename=row.filename,
            content_type=row.content_type,
            created_at=row.created_at,
        )


@router.post("/{project_id}/portrait", response_model=ProjectDTO)
async def upload_portrait_route(
    project_id: UUID,
    user: CurrentUser,
    session: DbSession,
    request: Request,
    file: UploadFileParam,
) -> ProjectDTO:
    storage: LocalStorage = request.app.state.storage
    payload = await file.read()
    async with session.begin():
        row = await commands.upload_portrait(
            project_id,
            filename=file.filename or "portrait.png",
            data=payload,
            auth=user,
            session=session,
            storage=storage,
        )
        return commands.project_to_dto(row)


@router.post("/{project_id}/approvals/analysis", response_model=ProjectDTO)
async def approve_analysis_route(
    project_id: UUID,
    body: ApprovalDTO,
    user: CurrentUser,
    session: DbSession,
) -> ProjectDTO:
    async with session.begin():
        return await commands.set_analysis_approval(project_id, approved=body.approved, auth=user, session=session)


@router.post("/{project_id}/approvals/authoring", response_model=ProjectDTO)
async def approve_authoring_route(
    project_id: UUID,
    body: ApprovalDTO,
    user: CurrentUser,
    session: DbSession,
) -> ProjectDTO:
    async with session.begin():
        return await commands.set_authoring_approval(project_id, approved=body.approved, auth=user, session=session)
