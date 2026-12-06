from pydantic import BaseModel, Field


class BlockLocator(BaseModel):
    document_id: str
    kind: str
    page: int | None = None
    slide: int | None = None
    paragraph_index: int | None = None
    heading_level: int | None = None


class ParsedBlock(BaseModel):
    locator: BlockLocator
    text: str
    structural: dict = Field(default_factory=dict)
