import asyncio
import json
from collections import defaultdict
from uuid import UUID

from jobs.dtos import JobEventDTO


class JobEventHub:
    def __init__(self) -> None:
        self._subscribers: dict[UUID, list[asyncio.Queue[JobEventDTO]]] = defaultdict(list)

    def subscribe(self, job_id: UUID) -> asyncio.Queue[JobEventDTO]:
        queue: asyncio.Queue[JobEventDTO] = asyncio.Queue()
        self._subscribers[job_id].append(queue)
        return queue

    def unsubscribe(self, job_id: UUID, queue: asyncio.Queue[JobEventDTO]) -> None:
        if job_id in self._subscribers and queue in self._subscribers[job_id]:
            self._subscribers[job_id].remove(queue)

    async def publish(self, event: JobEventDTO) -> None:
        for queue in list(self._subscribers.get(event.job_id, [])):
            await queue.put(event)

    @staticmethod
    def serialize_sse(event: JobEventDTO) -> str:
        payload = event.model_dump(mode="json", by_alias=True)
        return f"data: {json.dumps(payload)}\n\n"
