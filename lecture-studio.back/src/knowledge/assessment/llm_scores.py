from pydantic import BaseModel, Field

from infra.llm.client import GenerationOptions, Message, OpenAICompatibleLanguageModel


class EducationalScoreBatch(BaseModel):
    scores: list[EducationalScoreItem]


class EducationalScoreItem(BaseModel):
    block_index: int
    educational: float = Field(ge=0.0, le=1.0)
    rationale: str


async def score_educational_batch(
    *,
    llm: OpenAICompatibleLanguageModel,
    blocks: list[str],
    course_title: str,
) -> list[EducationalScoreItem]:
    if not blocks:
        return []
    numbered = "\n\n".join(f"[{i}] {text[:1200]}" for i, text in enumerate(blocks))
    messages = [
        Message(
            role="system",
            content=(
                "You rate educational value of course material blocks. "
                "Return JSON matching the schema. Scores are 0..1."
            ),
        ),
        Message(
            role="user",
            content=f"Course: {course_title}\n\nBlocks:\n{numbered}",
        ),
    ]
    batch = await llm.generate_structured(
        messages=messages,
        response_model=EducationalScoreBatch,
        options=GenerationOptions(temperature=0.1, max_tokens=2048),
    )
    return batch.scores
