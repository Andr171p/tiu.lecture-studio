from typing import Any

import jwt
from jwt import PyJWKClient

from auth.dtos import AuthUser
from auth.mapping import claims_to_auth_user
from common.exceptions import UnauthorizedError
from infra.keycloak.jwks import JwksCache


def _extract_roles(claims: dict[str, Any]) -> tuple[str, ...]:
    realm = claims.get("realm_access") or {}
    realm_roles = realm.get("roles") or []
    return tuple(str(r) for r in realm_roles)


class KeycloakTokenVerifier:
    def __init__(
        self,
        *,
        issuer: str,
        audience: str,
        jwks_url: str,
        jwks_cache: JwksCache,
    ) -> None:
        self._issuer = issuer
        self._audience = audience
        self._jwks_url = jwks_url
        self._jwks_cache = jwks_cache

    async def verify_access_token(self, token: str) -> AuthUser:
        keys = await self._jwks_cache.get_keys()
        jwk_client = PyJWKClient(self._jwks_url)
        jwk_client.fetch_data = lambda: keys  # type: ignore[method-assign]
        signing_key = jwk_client.get_signing_key_from_jwt(token)
        try:
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256", "RS384", "RS512", "ES256", "ES384", "ES512"],
                audience=self._audience,
                issuer=self._issuer,
                options={"require": ["exp", "sub"]},
            )
        except jwt.PyJWTError as exc:
            raise UnauthorizedError("Invalid access token") from exc
        sub = str(claims["sub"])
        email = claims.get("email")
        roles = _extract_roles(claims)
        return claims_to_auth_user(sub=sub, email=email, roles=roles)
