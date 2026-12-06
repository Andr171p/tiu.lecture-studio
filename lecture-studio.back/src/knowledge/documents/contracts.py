from pydantic import BaseModel, Field

from infra.parsers.types import BlockLocator


class DocumentBlock(BaseModel):
    id: str
    document_id: str
    locator: BlockLocator
    text: str
    structural: dict = Field(default_factory=dict)


class DocumentCorpus(BaseModel):
    project_id: str
    blocks: list[DocumentBlock] = Field(default_factory=list)
