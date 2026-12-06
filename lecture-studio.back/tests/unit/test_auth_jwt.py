import base64
import time
import uuid

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from infra.keycloak.jwks import JwksCache
from infra.keycloak.verifier import KeycloakTokenVerifier


def _int_to_b64(value: int) -> str:
    length = (value.bit_length() + 7) // 8
    return base64.urlsafe_b64encode(value.to_bytes(length, "big")).decode().rstrip("=")


def _generate_rsa() -> tuple[rsa.RSAPrivateKey, dict]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    numbers = private_key.public_key().public_numbers()
    jwk = {
        "keys": [
            {
                "kty": "RSA",
                "kid": "test-key",
                "use": "sig",
                "alg": "RS256",
                "n": _int_to_b64(numbers.n),
                "e": _int_to_b64(numbers.e),
            }
        ]
    }
    return private_key, jwk


async def test_jwt_verifier_accepts_valid_token() -> None:
    private_key, jwks = _generate_rsa()
    cache = JwksCache(jwks_url="http://issuer.test/jwks")

    async def _fake_get_keys():
        return jwks

    cache.get_keys = _fake_get_keys  # type: ignore[method-assign]

    verifier = KeycloakTokenVerifier(
        issuer="http://issuer.test/realms/lecture-studio",
        audience="lecture-studio",
        jwks_url="http://issuer.test/jwks",
        jwks_cache=cache,
    )
    now = int(time.time())
    token = jwt.encode(
        {
            "sub": str(uuid.uuid4()),
            "email": "teacher@example.com",
            "iss": "http://issuer.test/realms/lecture-studio",
            "aud": "lecture-studio",
            "exp": now + 300,
            "realm_access": {"roles": ["user"]},
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "test-key"},
    )
    auth_user = await verifier.verify_access_token(token)
    assert auth_user.user.email == "teacher@example.com"
    assert auth_user.type.value == "user"
