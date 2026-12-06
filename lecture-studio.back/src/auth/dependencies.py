from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from auth.dtos import Auth, AuthType, AuthUser
from auth.mapping import dev_disabled_auth_user
from common.exceptions import ForbiddenError, UnauthorizedError

_bearer = HTTPBearer(auto_error=False)


async def resolve_auth(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Auth:
    settings = request.app.state.settings
    if settings.auth_disabled:
        return dev_disabled_auth_user()
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing bearer token")
    verifier = request.app.state.token_verifier
    return await verifier.verify_access_token(credentials.credentials)


async def resolve_current_user(auth: Annotated[Auth, Depends(resolve_auth)]) -> AuthUser:
    if auth.type not in (AuthType.USER, AuthType.ADMIN) or auth.user is None:
        raise ForbiddenError("User access required")
    return auth  # type: ignore[return-value]


CurrentAuth = Annotated[Auth, Depends(resolve_auth)]
CurrentUser = Annotated[AuthUser, Depends(resolve_current_user)]
