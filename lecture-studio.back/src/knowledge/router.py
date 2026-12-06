from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from auth.dependencies import CurrentUser
from common.api_model import ApiModel
from infra.database.deps import DbSession
from infra.database.models import BlockScoreRow, ConceptRelationRow, ConceptRow, DocumentBlockRow, DocumentRow
from knowledge.concepts.contracts import ConceptNode, ConceptRelation, KnowledgeSnapshot
from projects import commands as project_commands

router = APIRouter(prefix="/projects", tags=["knowledge"])


class BlockScoreDTO(ApiModel):
    block_id: UUID
    text: str
    structural: float
    semantic: float
    educational: float
    uniqueness: float
    total: float
    rationale: str
    manual_total: float | None
    override_reason: str | None
    selected: bool


class OverrideScoreDTO(ApiModel):
    manual_total: float
    override_reason: str | None = None


class BlockSelectionDTO(ApiModel):
    selected: bool
    reason: str | None = None


@router.get("/{project_id}/knowledge/blocks", response_model=list[BlockScoreDTO])
async def list_scored_blocks(project_id: UUID, user: CurrentUser, session: DbSession) -> list[BlockScoreDTO]:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        rows = (
            await session.scalars(
                select(DocumentBlockRow)
                .options(selectinload(DocumentBlockRow.score))
                .join(DocumentRow, DocumentBlockRow.document_id == DocumentRow.id)
                .where(DocumentRow.project_id == project_id)
            )
        ).all()
        result: list[BlockScoreDTO] = []
        for row in rows:
            score = row.score
            if score is None:
                continue
            effective_total = score.manual_total if score.manual_total is not None else score.total
            result.append(
                BlockScoreDTO(
                    block_id=row.id,
                    text=row.text,
                    structural=score.structural,
                    semantic=score.semantic,
                    educational=score.educational,
                    uniqueness=score.uniqueness,
                    total=effective_total,
                    rationale=score.rationale,
                    manual_total=score.manual_total,
                    override_reason=score.override_reason,
                    selected=row.selected,
                )
            )
        return result


@router.patch("/{project_id}/knowledge/blocks/{block_id}/score", response_model=BlockScoreDTO)
async def override_block_score(
    project_id: UUID,
    block_id: UUID,
    body: OverrideScoreDTO,
    user: CurrentUser,
    session: DbSession,
) -> BlockScoreDTO:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        row = await session.get(DocumentBlockRow, block_id)
        if row is None:
            from common.exceptions import NotFoundError

            raise NotFoundError("Block not found")
        document = await session.get(DocumentRow, row.document_id)
        if document is None or document.project_id != project_id:
            from common.exceptions import NotFoundError

            raise NotFoundError("Block not found")
        score = await session.scalar(select(BlockScoreRow).where(BlockScoreRow.block_id == block_id))
        if score is None:
            from common.exceptions import NotFoundError

            raise NotFoundError("Score not found")
        score.manual_total = body.manual_total
        score.override_reason = body.override_reason
        await session.flush()
        return BlockScoreDTO(
            block_id=row.id,
            text=row.text,
            structural=score.structural,
            semantic=score.semantic,
            educational=score.educational,
            uniqueness=score.uniqueness,
            total=body.manual_total,
            rationale=score.rationale,
            manual_total=score.manual_total,
            override_reason=score.override_reason,
            selected=row.selected,
        )


@router.patch("/{project_id}/knowledge/blocks/{block_id}/selection", response_model=BlockScoreDTO)
async def update_block_selection(
    project_id: UUID,
    block_id: UUID,
    body: BlockSelectionDTO,
    user: CurrentUser,
    session: DbSession,
) -> BlockScoreDTO:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        row = await session.get(DocumentBlockRow, block_id)
        if row is None:
            from common.exceptions import NotFoundError

            raise NotFoundError("Block not found")
        document = await session.get(DocumentRow, row.document_id)
        if document is None or document.project_id != project_id:
            from common.exceptions import NotFoundError

            raise NotFoundError("Block not found")
        row.selected = body.selected
        if body.reason is not None:
            structural = dict(row.structural or {})
            structural["selection_reason"] = body.reason
            row.structural = structural
        score = await session.scalar(select(BlockScoreRow).where(BlockScoreRow.block_id == block_id))
        if score is None:
            from common.exceptions import NotFoundError

            raise NotFoundError("Score not found")
        await session.flush()
        effective_total = score.manual_total if score.manual_total is not None else score.total
        return BlockScoreDTO(
            block_id=row.id,
            text=row.text,
            structural=score.structural,
            semantic=score.semantic,
            educational=score.educational,
            uniqueness=score.uniqueness,
            total=effective_total,
            rationale=score.rationale,
            manual_total=score.manual_total,
            override_reason=score.override_reason,
            selected=row.selected,
        )


@router.get("/{project_id}/knowledge/graph", response_model=KnowledgeSnapshot)
async def get_knowledge_graph(project_id: UUID, user: CurrentUser, session: DbSession) -> KnowledgeSnapshot:
    async with session.begin():
        await project_commands.get_project_or_raise(project_id, auth=user, session=session)
        concepts = (await session.scalars(select(ConceptRow).where(ConceptRow.project_id == project_id))).all()
        relations = (
            await session.scalars(select(ConceptRelationRow).where(ConceptRelationRow.project_id == project_id))
        ).all()
        concept_ids = {c.id for c in concepts}
        return KnowledgeSnapshot(
            project_id=str(project_id),
            concepts=[
                ConceptNode(
                    id=str(c.id),
                    name=c.name,
                    description=c.description,
                    block_refs=list(c.block_refs),
                    included_in_lecture=c.included_in_lecture,
                )
                for c in concepts
            ],
            relations=[
                ConceptRelation(
                    id=str(r.id),
                    source_id=str(r.source_id),
                    target_id=str(r.target_id),
                    relation_type=r.relation_type,
                    confirmed=r.confirmed,
                )
                for r in relations
                if r.source_id in concept_ids and r.target_id in concept_ids and r.source_id != r.target_id
            ],
        )
