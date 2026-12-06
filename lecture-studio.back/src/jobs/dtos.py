from datetime import datetime
from uuid import UUID

from common.api_model import ApiModel


class JobDTO(ApiModel):
    id: UUID
    project_id: UUID
    workflow_type: str
    status: str
    progress: int
    message: str
    error: str | None
    created_at: datetime
    updated_at: datetime


class JobEventDTO(ApiModel):
    job_id: UUID
    status: str
    progress: int
    message: str
    error: str | None
