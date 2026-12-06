from auth.dtos import AuthType, AuthUser, User

ADMIN_ROLE = "admin"


def claims_to_auth_user(*, sub: str, email: str | None, roles: tuple[str, ...]) -> AuthUser:
    auth_type = AuthType.ADMIN if ADMIN_ROLE in roles else AuthType.USER
    user = User(id=sub, email=email, roles=roles)
    return AuthUser(id=sub, type=auth_type, user=user)


def dev_disabled_auth_user() -> AuthUser:
    user = User(id="dev-user", email="teacher@local.test", roles=("user",))
    return AuthUser(id=user.id, type=AuthType.USER, user=user)
