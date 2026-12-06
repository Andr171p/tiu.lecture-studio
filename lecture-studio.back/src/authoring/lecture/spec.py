from pydantic import Field

from common.api_model import ApiModel


class LectureSection(ApiModel):
    title: str
    summary: str
    block_refs: list[str] = Field(default_factory=list)
    spoken_text: str = ""


class LectureSpec(ApiModel):
    project_id: str
    title: str
    introduction: str
    sections: list[LectureSection] = Field(default_factory=list)
    conclusion: str = ""
    source_refs: list[str] = Field(default_factory=list)
