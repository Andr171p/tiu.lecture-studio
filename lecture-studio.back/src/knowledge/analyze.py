import uuid

from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from infra.database.models import (
    BlockScoreRow,
    ConceptRelationRow,
    ConceptRow,
    DocumentBlockRow,
    DocumentRow,
    ProjectRow,
)
from infra.embeddings.client import OpenAICompatibleEmbeddingModel
from infra.llm.client import Message, OpenAICompatibleLanguageModel, StubLanguageModel
from infra.parsers.dispatch import parse_document
from infra.storage.local import LocalStorage
from knowledge.assessment.coverage import meets_minimum_coverage, topic_coverage
from knowledge.assessment.llm_scores import EducationalScoreItem, score_educational_batch
from knowledge.assessment.ranking import RankedBlock, select_top_k
from knowledge.assessment.scoring import (
    ScoreWeights,
    semantic_centrality_score,
    structural_score,
    uniqueness_score,
    weighted_total,
)
from knowledge.concepts.contracts import ConceptNode, ConceptRelation, KnowledgeSnapshot


class ConceptExtraction(BaseModel):
    concepts: list[ConceptNode]
    relations: list[ConceptRelation] = Field(default_factory=list)


async def run_analyze_course(
    *,
    session: AsyncSession,
    project_id: uuid.UUID,
    storage: LocalStorage,
    embeddings: OpenAICompatibleEmbeddingModel,
    llm: OpenAICompatibleLanguageModel | StubLanguageModel,
    top_k: int = 40,
    threshold: float = 0.35,
    min_topic_coverage: float = 0.2,
) -> KnowledgeSnapshot:
    project = await session.get(ProjectRow, project_id)
    if project is None:
        msg = "Project not found"
        raise ValueError(msg)

    documents = (
        await session.scalars(select(DocumentRow).where(DocumentRow.project_id == project_id))
    ).all()

    doc_ids = select(DocumentRow.id).where(DocumentRow.project_id == project_id)
    block_ids = select(DocumentBlockRow.id).where(DocumentBlockRow.document_id.in_(doc_ids))
    await session.execute(delete(BlockScoreRow).where(BlockScoreRow.block_id.in_(block_ids)))
    await session.execute(delete(DocumentBlockRow).where(DocumentBlockRow.document_id.in_(doc_ids)))
    await session.execute(delete(ConceptRow).where(ConceptRow.project_id == project_id))
    await session.execute(delete(ConceptRelationRow).where(ConceptRelationRow.project_id == project_id))
    await session.flush()

    block_rows: list[DocumentBlockRow] = []
    for document in documents:
        parsed = parse_document(
            path=storage.resolve(document.storage_path),
            document_id=str(document.id),
            content_type=document.content_type,
            filename=document.filename,
        )
        for block in parsed:
            row = DocumentBlockRow(
                document_id=document.id,
                locator=block.locator.model_dump(),
                text=block.text,
                structural=block.structural,
            )
            session.add(row)
            block_rows.append(row)
    await session.flush()

    texts = [row.text for row in block_rows]
    vectors = await embeddings.embed_texts(texts)

    educational_items: list[EducationalScoreItem] = []
    if isinstance(llm, StubLanguageModel):
        educational_items = [
            EducationalScoreItem(block_index=i, educational=0.55, rationale="Stub educational score")
            for i in range(len(block_rows))
        ]
    else:
        educational_items = await score_educational_batch(
            llm=llm,
            blocks=texts,
            course_title=project.title,
        )
    edu_by_index = {item.block_index: item for item in educational_items}

    ranked: list[RankedBlock] = []
    weights = ScoreWeights()
    for index, row in enumerate(block_rows):
        vector = vectors[index]
        corp = [v for j, v in enumerate(vectors) if j != index]
        structural = structural_score(structural=row.structural)
        semantic = semantic_centrality_score(vector=vector, corpus_vectors=corp)
        educational = edu_by_index.get(index, EducationalScoreItem(block_index=index, educational=0.4, rationale=""))
        educational_val = educational.educational
        uniqueness = uniqueness_score(vector=vector, corpus_vectors=corp)
        total = weighted_total(
            structural=structural,
            semantic=semantic,
            educational=educational_val,
            uniqueness=uniqueness,
            weights=weights,
        )
        score_row = BlockScoreRow(
            block_id=row.id,
            structural=structural,
            semantic=semantic,
            educational=educational_val,
            uniqueness=uniqueness,
            total=total,
            rationale=educational.rationale,
        )
        session.add(score_row)
        ranked.append(RankedBlock(block_id=row.id, total=total))

    selected = select_top_k(ranked, top_k=top_k, threshold=threshold)
    selected_ids = {item.block_id for item in selected}

    topics = list(project.settings.get("required_topics") or [])
    block_topic_map: dict[str, list[str]] = {}
    for row in block_rows:
        block_topic_map[str(row.id)] = topics[:1] if topics else ["general"]

    coverage = topic_coverage(
        topics=topics or ["general"],
        block_topic_map=block_topic_map,
        selected_block_ids={str(i) for i in selected_ids},
    )
    if topics and not meets_minimum_coverage(coverage, minimum=min_topic_coverage):
        for item in ranked:
            if item.block_id in selected_ids:
                continue
            selected_ids.add(item.block_id)
            coverage = topic_coverage(
                topics=topics,
                block_topic_map=block_topic_map,
                selected_block_ids={str(i) for i in selected_ids},
            )
            if meets_minimum_coverage(coverage, minimum=min_topic_coverage):
                break

    for row in block_rows:
        row.selected = row.id in selected_ids

    concept_payload = await _extract_concepts(llm=llm, project_title=project.title, blocks=block_rows[:20])
    for concept in concept_payload.concepts:
        session.add(
            ConceptRow(
                id=uuid.UUID(concept.id) if _is_uuid(concept.id) else uuid.uuid4(),
                project_id=project_id,
                name=concept.name,
                description=concept.description,
                block_refs=concept.block_refs,
                included_in_lecture=concept.included_in_lecture,
            )
        )
    for relation in concept_payload.relations:
        session.add(
            ConceptRelationRow(
                project_id=project_id,
                source_id=uuid.UUID(relation.source_id) if _is_uuid(relation.source_id) else uuid.uuid4(),
                target_id=uuid.UUID(relation.target_id) if _is_uuid(relation.target_id) else uuid.uuid4(),
                relation_type=relation.relation_type,
                confirmed=relation.confirmed,
            )
        )
    await session.flush()

    concepts_db = (
        await session.scalars(select(ConceptRow).where(ConceptRow.project_id == project_id))
    ).all()
    relations_db = (
        await session.scalars(select(ConceptRelationRow).where(ConceptRelationRow.project_id == project_id))
    ).all()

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
            for c in concepts_db
        ],
        relations=[
            ConceptRelation(
                id=str(r.id),
                source_id=str(r.source_id),
                target_id=str(r.target_id),
                relation_type=r.relation_type,
                confirmed=r.confirmed,
            )
            for r in relations_db
        ],
    )


def _is_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
    except ValueError:
        return False
    return True


async def _extract_concepts(
    *,
    llm: OpenAICompatibleLanguageModel | StubLanguageModel,
    project_title: str,
    blocks: list[DocumentBlockRow],
) -> ConceptExtraction:
    if isinstance(llm, StubLanguageModel):
        concepts = []
        for index, block in enumerate(blocks[:5]):
            concepts.append(
                ConceptNode(
                    id=str(uuid.uuid4()),
                    name=f"Concept {index + 1}",
                    description=block.text[:120],
                    block_refs=[str(block.id)],
                )
            )
        return ConceptExtraction(concepts=concepts, relations=[])

    excerpt = "\n".join(f"- {b.text[:300]}" for b in blocks)
    messages = [
        Message(role="system", content="Extract key course concepts and relations as JSON."),
        Message(role="user", content=f"Course: {project_title}\n\nBlocks:\n{excerpt}"),
    ]
    return await llm.generate_structured(messages=messages, response_model=ConceptExtraction)
