from pydantic import Field

from common.api_model import ApiModel


class ConceptNode(ApiModel):
    id: str
    name: str
    description: str = ""
    block_refs: list[str] = Field(default_factory=list)
    included_in_lecture: bool = True


class ConceptRelation(ApiModel):
    id: str
    source_id: str
    target_id: str
    relation_type: str
    confirmed: bool = False


class KnowledgeSnapshot(ApiModel):
    project_id: str
    concepts: list[ConceptNode] = Field(default_factory=list)
    relations: list[ConceptRelation] = Field(default_factory=list)
