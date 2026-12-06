"""TaskIQ worker entrypoint: taskiq worker worker:broker"""

import asyncio

from bootstrap import build_app
from config import get_settings

settings = get_settings()
app = build_app(settings)


async def _startup() -> None:
    await app.state.broker.startup()


asyncio.run(_startup())
broker = app.state.broker
