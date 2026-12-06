from datetime import datetime
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import FileResponse
from sqlalchemy import select

from auth.dependencies import CurrentUser
from common.api_model import ApiModel
from common.exceptions import NotFoundError
from infra.database.deps import DbSession
from infra.database.models import ArtifactRow
from projects import commands as project_commands

router = APIRouter(prefix="/projects", tags=["artifacts"])

_CONTENT_TYPES: dict[str, str] = {
    "video": "video/mp4",
    "speech": "audio/wav",
    "audio": "audio/wav",
    "subtitles": "text/plain; charset=utf-8",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "presentation": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "script": "text/markdown; charset=utf-8",
    "pdf": "application/pdf",
}

_EXTENSIONS: dict[str, str] = {
    "video": "mp4",
    "speech": "wav",
    "audio": "wav",
    "subtitles": "srt",
    "pptx": "pptx",
    "presentation": "pptx",
    "script": "md",
    "pdf": "pdf",
}


class ArtifactItemDTO(ApiModel):
    kind: str
    download_path: str
    revision: int = 1
    created_at: datetime | None = None


@router.get("/{project_id}/artifacts", response_model=list[ArtifactItemDTO])
async def list_project_artifacts(
    project_id: UUID,
    user: CurrentUser,
    session: DbSession,
) -> list[ArtifactItemDTO]:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        rows = (
            await session.scalars(
                select(ArtifactRow)
                .where(ArtifactRow.project_id == project_id)
                .order_by(
                    ArtifactRow.kind,
                    ArtifactRow.created_at.desc(),
                    ArtifactRow.revision.desc(),
                )
            )
        ).all()
        seen: set[str] = set()
        items: list[ArtifactItemDTO] = []
        for row in rows:
            if row.kind in seen:
                continue
            seen.add(row.kind)
            items.append(
                ArtifactItemDTO(
                    kind=row.kind,
                    download_path=f"/api/v1/projects/{project_id}/artifacts/{row.kind}/download",
                    revision=row.revision,
                    created_at=row.created_at,
                )
            )
        return items


@router.get("/{project_id}/artifacts/{kind}/download")
async def download_project_artifact(
    project_id: UUID,
    kind: str,
    user: CurrentUser,
    session: DbSession,
) -> FileResponse:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        row = await session.scalar(
            select(ArtifactRow)
            .where(ArtifactRow.project_id == project_id, ArtifactRow.kind == kind)
            .order_by(ArtifactRow.created_at.desc(), ArtifactRow.revision.desc())
        )
        if row is None:
            raise NotFoundError("Artifact not found")
        path = row.storage_path
        extension = _EXTENSIONS.get(kind, "bin")
        filename = f"{project_id}-{kind}.{extension}"
    media_type = _CONTENT_TYPES.get(kind, "application/octet-stream")
    return FileResponse(
        path,
        media_type=media_type,
        filename=filename,
        content_disposition_type="inline",
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "Pragma": "no-cache",
        },
    )
