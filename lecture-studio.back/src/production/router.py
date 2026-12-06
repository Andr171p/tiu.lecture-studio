from uuid import UUID

from fastapi import APIRouter

from auth.dependencies import CurrentUser
from common.api_model import ApiModel
from infra.database.deps import DbSession
from infra.database.models import ProjectRow
from projects import commands as project_commands

router = APIRouter(prefix="/projects", tags=["production"])

SILERO_VOICES: list[tuple[str, str]] = [
    ("aidar", "Aidar"),
    ("baya", "Baya"),
    ("kseniya", "Kseniya"),
    ("xenia", "Xenia"),
    ("eugene", "Eugene"),
]


class VoiceDTO(ApiModel):
    id: str
    name: str


class ProductionSettingsDTO(ApiModel):
    voice_id: str | None = None
    avatar_enabled: bool = False
    consent_given: bool = False


def _production_settings(project: ProjectRow) -> ProductionSettingsDTO:
    raw = (project.settings or {}).get("production") or {}
    return ProductionSettingsDTO.model_validate(raw)


def _write_production_settings(project: ProjectRow, data: ProductionSettingsDTO) -> None:
    settings = dict(project.settings or {})
    settings["production"] = data.model_dump()
    project.settings = settings


@router.get("/{project_id}/production/settings", response_model=ProductionSettingsDTO)
async def get_production_settings(
    project_id: UUID,
    user: CurrentUser,
    session: DbSession,
) -> ProductionSettingsDTO:
    async with session.begin():
        row = await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        return _production_settings(row)


@router.patch("/{project_id}/production/settings", response_model=ProductionSettingsDTO)
async def patch_production_settings(
    project_id: UUID,
    body: ProductionSettingsDTO,
    user: CurrentUser,
    session: DbSession,
) -> ProductionSettingsDTO:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        row = await session.get(ProjectRow, project_id)
        if row is None:
            from common.exceptions import NotFoundError

            raise NotFoundError("Project not found")
        _write_production_settings(row, body)
        await session.flush()
        return _production_settings(row)


@router.get("/{project_id}/production/voices", response_model=list[VoiceDTO])
async def list_production_voices(
    project_id: UUID,
    user: CurrentUser,
    session: DbSession,
) -> list[VoiceDTO]:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
    return [VoiceDTO(id=voice_id, name=label) for voice_id, label in SILERO_VOICES]
