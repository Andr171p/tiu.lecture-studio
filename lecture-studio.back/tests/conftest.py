import os
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("REDIS_URL", "memory://")
os.environ.setdefault("AUTH_DISABLED", "true")
os.environ.setdefault("STORAGE_ROOT", str(Path(__file__).resolve().parent / ".tmp_storage"))

from bootstrap import build_app
from config import Settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        redis_url="memory://",
        storage_root=tmp_path / "storage",
        auth_disabled=True,
        models_api_key="",
    )


@pytest.fixture
async def app(settings: Settings):
    return build_app(settings)


@pytest.fixture
async def client(app) -> AsyncIterator[AsyncClient]:
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac
