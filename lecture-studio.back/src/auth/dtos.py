from typing import Literal

from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class AuthType(StrEnum):
    USER = "user"
    ADMIN = "admin"
    CLIENT = "client"


class User(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    email: str | None = None
    roles: tuple[str, ...] = ()


class Auth(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    type: AuthType
    user: User | None = None


class AuthUser(Auth):
    type: Literal[AuthType.USER, AuthType.ADMIN]
    user: User

    @property
    def is_admin(self) -> bool:
        return self.type == AuthType.ADMIN


class AuthClient(Auth):
    type: Literal[AuthType.CLIENT] = AuthType.CLIENT
    user: None = None
