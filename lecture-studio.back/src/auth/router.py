from fastapi import APIRouter

from auth.dependencies import CurrentUser
from auth.dtos import AuthUser, User
from common.api_model import ApiModel

router = APIRouter(prefix="/auth", tags=["auth"])


class MeUserResponse(ApiModel):
    id: str
    email: str | None = None
    roles: list[str] = []


class MeResponse(ApiModel):
    id: str
    type: str
    user: MeUserResponse


@router.get("/me", response_model=MeResponse)
async def get_me(auth: CurrentUser) -> MeResponse:
    user = auth.user
    return MeResponse(
        id=auth.id,
        type=auth.type.value,
        user=MeUserResponse(
            id=user.id,
            email=user.email,
            roles=list(user.roles),
        ),
    )
