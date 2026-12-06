from uuid import UUID

from fastapi import APIRouter, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from auth.dependencies import CurrentUser
from authoring.lecture.spec import LectureSpec
from authoring.presentation.patch import apply_slide_patch
from authoring.presentation.spec import PresentationSpec, SlideSpec
from authoring.visuals.diagram import DiagramSpec, render_diagram_svg
from common.api_model import ApiModel
from infra.database.deps import DbSession
from infra.database.models import LectureRevisionRow, PresentationRevisionRow
from infra.office.pdf_export import export_pdf
from infra.office.pptx_export import export_pptx
from infra.office.script_export import export_script_markdown
from projects import commands as project_commands

router = APIRouter(prefix="/projects", tags=["authoring"])


async def _latest_presentation(session: AsyncSession, project_id: UUID) -> PresentationSpec:
    row = await session.scalar(
        select(PresentationRevisionRow)
        .where(PresentationRevisionRow.project_id == project_id)
        .order_by(PresentationRevisionRow.version.desc())
    )
    if row is None:
        from common.exceptions import NotFoundError

        raise NotFoundError("Presentation not found")
    return PresentationSpec.model_validate(row.spec)

PRESENTATION_THEMES: list[tuple[str, str]] = [
    ("academic", "Academic"),
    ("minimal", "Minimal"),
    ("technical", "Technical"),
    ("editorial", "Editorial"),
]


class ThemeDTO(ApiModel):
    id: str
    name: str


class PatchSlideDTO(ApiModel):
    version: int
    slide: SlideSpec


@router.get("/{project_id}/authoring/lecture", response_model=LectureSpec)
async def get_lecture_spec(project_id: UUID, user: CurrentUser, session: DbSession) -> LectureSpec:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        row = await session.scalar(
            select(LectureRevisionRow)
            .where(LectureRevisionRow.project_id == project_id)
            .order_by(LectureRevisionRow.version.desc())
        )
        if row is None:
            return LectureSpec(project_id=str(project_id), title="")
        return LectureSpec.model_validate(row.spec)


@router.get("/{project_id}/authoring/presentation/themes", response_model=list[ThemeDTO])
async def list_presentation_themes(
    project_id: UUID,
    user: CurrentUser,
    session: DbSession,
) -> list[ThemeDTO]:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
    return [ThemeDTO(id=theme_id, name=label) for theme_id, label in PRESENTATION_THEMES]


@router.get("/{project_id}/authoring/presentation", response_model=PresentationSpec)
async def get_presentation_spec(project_id: UUID, user: CurrentUser, session: DbSession) -> PresentationSpec:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        row = await session.scalar(
            select(PresentationRevisionRow)
            .where(PresentationRevisionRow.project_id == project_id)
            .order_by(PresentationRevisionRow.version.desc())
        )
        if row is None:
            return PresentationSpec(project_id=str(project_id))
        return PresentationSpec.model_validate(row.spec)


@router.patch("/{project_id}/authoring/presentation/slides/{slide_id}", response_model=PresentationSpec)
async def patch_slide(
    project_id: UUID,
    slide_id: str,
    body: PatchSlideDTO,
    user: CurrentUser,
    session: DbSession,
) -> PresentationSpec:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        row = await session.scalar(
            select(PresentationRevisionRow)
            .where(PresentationRevisionRow.project_id == project_id)
            .order_by(PresentationRevisionRow.version.desc())
        )
        if row is None:
            from common.exceptions import NotFoundError

            raise NotFoundError("Presentation not found")
        spec = PresentationSpec.model_validate(row.spec)
        updated = apply_slide_patch(
            spec,
            slide_id=slide_id,
            expected_version=body.version,
            patch=body.slide,
        )
        new_row = PresentationRevisionRow(
            project_id=project_id,
            version=row.version + 1,
            theme_id=row.theme_id,
            spec=updated.model_dump(),
        )
        session.add(new_row)
        await session.flush()
        return updated


@router.get("/{project_id}/authoring/presentation/export/pptx")
async def export_presentation_pptx(project_id: UUID, user: CurrentUser, session: DbSession) -> Response:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        spec = await _latest_presentation(session, project_id)
    data = export_pptx(spec)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={"Content-Disposition": f'attachment; filename="{project_id}.pptx"'},
    )


@router.get("/{project_id}/authoring/presentation/export/pdf")
async def export_presentation_pdf(project_id: UUID, user: CurrentUser, session: DbSession) -> Response:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        spec = await _latest_presentation(session, project_id)
    data = export_pdf(spec)
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{project_id}.pdf"'},
    )


@router.get("/{project_id}/authoring/presentation/export/script")
async def export_presentation_script(project_id: UUID, user: CurrentUser, session: DbSession) -> Response:
    async with session.begin():
        project = await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        spec = await _latest_presentation(session, project_id)
        title = project.title
    data = export_script_markdown(spec, title=title).encode("utf-8")
    return Response(
        content=data,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{project_id}-script.md"'},
    )


@router.get("/{project_id}/authoring/presentation/slides/{slide_id}/diagram.svg")
async def render_slide_diagram(project_id: UUID, slide_id: str, user: CurrentUser, session: DbSession) -> Response:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        row = await session.scalar(
            select(PresentationRevisionRow)
            .where(PresentationRevisionRow.project_id == project_id)
            .order_by(PresentationRevisionRow.version.desc())
        )
        if row is None:
            from common.exceptions import NotFoundError

            raise NotFoundError("Presentation not found")
        spec = PresentationSpec.model_validate(row.spec)
    slide = next((s for s in spec.slides if s.id == slide_id), None)
    if slide is None or slide.diagram is None:
        return Response(content=render_diagram_svg(DiagramSpec()), media_type="image/svg+xml")
    return Response(content=render_diagram_svg(slide.diagram), media_type="image/svg+xml")
