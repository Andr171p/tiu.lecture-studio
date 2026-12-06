from taskiq import AsyncTaskiqDecoratedTask, InMemoryBroker
from taskiq_redis import RedisAsyncResultBackend, RedisStreamBroker

from config import Settings

_broker: InMemoryBroker | RedisStreamBroker | None = None


def get_broker(settings: Settings) -> InMemoryBroker | RedisStreamBroker:
    global _broker
    if _broker is not None:
        return _broker
    if settings.redis_url.startswith("memory://"):
        _broker = InMemoryBroker()
        return _broker
    _broker = RedisStreamBroker(url=settings.redis_url).with_result_backend(
        RedisAsyncResultBackend(redis_url=settings.redis_url)
    )
    return _broker


def task_decorator(broker: InMemoryBroker | RedisStreamBroker):
    return broker.task


TaskFn = AsyncTaskiqDecoratedTask
