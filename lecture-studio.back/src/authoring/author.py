import json
import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from authoring.lecture.spec import LectureSection, LectureSpec
from authoring.presentation.spec import PresentationSpec, SlideSpec
from authoring.visuals.diagram import DiagramEdge, DiagramNode, DiagramSpec
from infra.database.models import (
    ArtifactRow,
    DocumentBlockRow,
    DocumentRow,
    LectureRevisionRow,
    PresentationRevisionRow,
    ProjectRow,
)
from infra.llm.client import GenerationOptions, Message, StructuredGenerationError, StubLanguageModel
from infra.office.pptx_export import write_pptx
from infra.storage.local import LocalStorage

logger = logging.getLogger(__name__)


async def run_author_lecture(
    *,
    session: AsyncSession,
    project_id: uuid.UUID,
    storage: LocalStorage,
    llm,
    theme_id: str = "academic",
) -> tuple[LectureSpec, PresentationSpec]:
    project = await session.get(ProjectRow, project_id)
    if project is None:
        msg = "Project not found"
        raise ValueError(msg)

    blocks = (
        await session.scalars(
            select(DocumentBlockRow)
            .join(DocumentRow, DocumentBlockRow.document_id == DocumentRow.id)
            .where(DocumentRow.project_id == project_id, DocumentBlockRow.selected.is_(True))
        )
    ).all()
    if not blocks:
        blocks = (
            await session.scalars(
                select(DocumentBlockRow)
                .join(DocumentRow, DocumentBlockRow.document_id == DocumentRow.id)
                .where(DocumentRow.project_id == project_id)
                .limit(12)
            )
        ).all()

    lecture = _build_lecture_spec(project=project, blocks=blocks)

    if not isinstance(llm, StubLanguageModel):
        try:
            lecture = await _polish_lecture(llm=llm, lecture=lecture)
        except (StructuredGenerationError, Exception) as exc:  # noqa: BLE001
            logger.warning("lecture polish failed, using deterministic draft: %s", exc)

    presentation = _build_presentation_spec(project_id=str(project_id), theme_id=theme_id, lecture=lecture)

    prev_lecture = await session.scalar(
        select(LectureRevisionRow)
        .where(LectureRevisionRow.project_id == project_id)
        .order_by(LectureRevisionRow.version.desc())
    )
    lecture_version = (prev_lecture.version + 1) if prev_lecture else 1
    session.add(
        LectureRevisionRow(
            project_id=project_id,
            version=lecture_version,
            spec=lecture.model_dump(),
        )
    )

    prev = await session.scalar(
        select(PresentationRevisionRow)
        .where(PresentationRevisionRow.project_id == project_id)
        .order_by(PresentationRevisionRow.version.desc())
    )
    version = (prev.version + 1) if prev else 1
    session.add(
        PresentationRevisionRow(
            project_id=project_id,
            version=version,
            theme_id=theme_id,
            spec=presentation.model_dump(),
        )
    )
    await session.flush()

    pptx_path = storage.artifact_path(project_id, "presentation", "pptx")
    await write_pptx(pptx_path, presentation)
    md_path = storage.artifact_path(project_id, "script", "md")
    await storage.write_text(md_path, _lecture_markdown(lecture))
    session.add(ArtifactRow(project_id=project_id, kind="pptx", storage_path=str(pptx_path)))
    session.add(ArtifactRow(project_id=project_id, kind="script", storage_path=str(md_path)))

    return lecture, presentation


async def _polish_lecture(*, llm, lecture: LectureSpec) -> LectureSpec:
    """Ask the model for a compact rewrite; fall back to the deterministic draft on failure."""
    compact = {
        "title": lecture.title,
        "introduction": lecture.introduction,
        "conclusion": lecture.conclusion,
        "sections": [
            {
                "title": section.title,
                "summary": section.summary[:240],
                "spoken_text": section.spoken_text[:320],
                "block_refs": section.block_refs,
            }
            for section in lecture.sections[:8]
        ],
        "source_refs": lecture.source_refs[:8],
        "project_id": lecture.project_id,
    }
    messages = [
        Message(
            role="system",
            content=(
                "Ты редактор учебной лекции. Улучши связность introduction/sections/conclusion. "
                "Сохрани project_id, block_refs и source_refs без изменений. "
                "Каждый spoken_text — 2–4 коротких предложения на русском."
            ),
        ),
        Message(role="user", content=json.dumps(compact, ensure_ascii=False)),
    ]
    polished = await llm.generate_structured(
        messages=messages,
        response_model=LectureSpec,
        options=GenerationOptions(temperature=0.2, max_tokens=4096),
    )
    # Preserve refs from the deterministic draft if the model drops them.
    if not polished.source_refs:
        polished = polished.model_copy(update={"source_refs": lecture.source_refs})
    fixed_sections: list[LectureSection] = []
    for index, section in enumerate(polished.sections):
        refs = section.block_refs or (
            lecture.sections[index].block_refs if index < len(lecture.sections) else []
        )
        fixed_sections.append(section.model_copy(update={"block_refs": refs}))
    return polished.model_copy(
        update={
            "project_id": lecture.project_id,
            "sections": fixed_sections,
            "title": polished.title or lecture.title,
        }
    )


def _build_lecture_spec(*, project: ProjectRow, blocks: list[DocumentBlockRow]) -> LectureSpec:
    sections: list[LectureSection] = []
    for index, block in enumerate(blocks[:8]):
        title = block.text.split("\n", 1)[0][:80]
        sections.append(
            LectureSection(
                title=title or f"Раздел {index + 1}",
                summary=block.text[:400],
                block_refs=[str(block.id)],
                spoken_text=block.text[:500],
            )
        )
    return LectureSpec(
        project_id=str(project.id),
        title=project.title,
        introduction=f"Заключительная лекция по курсу «{project.title}».",
        sections=sections,
        conclusion="Спасибо за внимание. Кратко повторите ключевые понятия курса.",
        source_refs=[str(block.id) for block in blocks[:8]],
    )


def _build_presentation_spec(*, project_id: str, theme_id: str, lecture: LectureSpec) -> PresentationSpec:
    slides: list[SlideSpec] = [
        SlideSpec(
            id=str(uuid.uuid4()),
            title=lecture.title,
            layout="title",
            bullets=[lecture.introduction],
            speaker_notes=lecture.introduction,
            spoken_text=lecture.introduction,
            block_refs=lecture.source_refs[:1],
            version=1,
        )
    ]
    for section in lecture.sections:
        diagram = None
        if len(section.block_refs) > 1:
            diagram = DiagramSpec(
                title=section.title,
                nodes=[
                    DiagramNode(id=ref, label=f"N{i + 1}")
                    for i, ref in enumerate(section.block_refs[:3])
                ],
                edges=(
                    [
                        DiagramEdge(
                            source=section.block_refs[0],
                            target=section.block_refs[min(1, len(section.block_refs) - 1)],
                        )
                    ]
                    if len(section.block_refs) > 1
                    else []
                ),
            )
        bullets = [section.summary[:180]] if section.summary else []
        slides.append(
            SlideSpec(
                id=str(uuid.uuid4()),
                title=section.title,
                layout="bullet",
                bullets=bullets,
                speaker_notes=section.summary,
                spoken_text=section.spoken_text or section.summary,
                block_refs=section.block_refs,
                diagram=diagram,
                version=1,
            )
        )
    slides.append(
        SlideSpec(
            id=str(uuid.uuid4()),
            title="Выводы",
            bullets=[lecture.conclusion],
            speaker_notes=lecture.conclusion,
            spoken_text=lecture.conclusion,
            version=1,
        )
    )
    return PresentationSpec(project_id=project_id, theme_id=theme_id, slides=slides)


def _lecture_markdown(lecture: LectureSpec) -> str:
    lines = [f"# {lecture.title}", "", lecture.introduction, ""]
    for index, section in enumerate(lecture.sections, start=1):
        lines.extend(
            [f"## Слайд {index + 1}: {section.title}", section.spoken_text or section.summary, ""]
        )
    lines.extend(["## Заключение", lecture.conclusion])
    return "\n".join(lines)
