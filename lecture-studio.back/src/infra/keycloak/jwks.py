from typing import Any

import time

import httpx


class JwksCache:
    def __init__(self, *, jwks_url: str, ttl_seconds: int = 300) -> None:
        self._jwks_url = jwks_url
        self._ttl_seconds = ttl_seconds
        self._keys: dict[str, Any] | None = None
        self._fetched_at: float = 0.0

    async def get_keys(self) -> dict[str, Any]:
        now = time.monotonic()
        if self._keys is not None and (now - self._fetched_at) < self._ttl_seconds:
            return self._keys
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(self._jwks_url)
            response.raise_for_status()
            payload = response.json()
        self._keys = payload
        self._fetched_at = now
        return payload
