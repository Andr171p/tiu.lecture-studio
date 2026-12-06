from datetime import datetime
from uuid import UUID

from pydantic import Field

from common.api_model import ApiModel


class ProjectSettingsDTO(ApiModel):
    target_duration_minutes: int = 8
    required_topics: list[str] = Field(default_factory=list)
    tone: str = "academic"
    theme_id: str = "academic"


class CreateProjectDTO(ApiModel):
    title: str
    description: str | None = None
    settings: ProjectSettingsDTO | None = None


class UpdateProjectDTO(ApiModel):
    title: str | None = None
    description: str | None = None
    settings: ProjectSettingsDTO | None = None


class ProjectDTO(ApiModel):
    id: UUID
    title: str
    description: str | None
    settings: ProjectSettingsDTO
    analysis_approved: bool
    authoring_approved: bool
    portrait_uploaded: bool
    created_at: datetime
    updated_at: datetime


class DocumentDTO(ApiModel):
    id: UUID
    filename: str
    content_type: str
    created_at: datetime


class ApprovalDTO(ApiModel):
    approved: bool
