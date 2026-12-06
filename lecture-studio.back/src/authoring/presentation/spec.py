from pydantic import Field

from authoring.visuals.diagram import DiagramSpec
from common.api_model import ApiModel


class SlideSpec(ApiModel):
    id: str
    title: str
    layout: str = "bullet"
    bullets: list[str] = Field(default_factory=list)
    speaker_notes: str = ""
    spoken_text: str = ""
    block_refs: list[str] = Field(default_factory=list)
    diagram: DiagramSpec | None = None
    version: int = 1


class PresentationSpec(ApiModel):
    project_id: str
    theme_id: str = "academic"
    slides: list[SlideSpec] = Field(default_factory=list)
