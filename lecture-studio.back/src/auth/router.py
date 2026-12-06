from fastapi import APIRouter

from auth.dependencies import CurrentUser
from common.api_model import ApiModel

router = APIRouter(prefix="/auth", tags=["auth"])


class MeResponse(ApiModel):
    id: str
    email: str | None
    roles: list[str]
    is_admin: bool


@router.get("/me", response_model=MeResponse)
async def get_me(user: CurrentUser) -> MeResponse:
    return MeResponse(
        id=user.user.id,
        email=user.user.email,
        roles=list(user.user.roles),
        is_admin=user.is_admin,
    )
