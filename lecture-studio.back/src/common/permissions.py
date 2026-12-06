from auth.dtos import AuthUser
from common.exceptions import ForbiddenError


def ensure_project_owner(*, auth: AuthUser, owner_id: str) -> None:
    if auth.is_admin:
        return
    if auth.user.id != owner_id:
        raise ForbiddenError("Not allowed to access this project")
