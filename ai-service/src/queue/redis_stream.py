from redis.asyncio import Redis
from src.config import (
    REDIS_STREAM_MAXLEN,
    REDIS_STREAM_PREFIX,
    REDIS_STREAM_TTL_SECONDS,
    REDIS_URL,
)


class RedisStreamPublisher:
    """Publisher to write streaming responses (tokens, done, error) to Redis Streams."""

    def __init__(self, client: Redis | None = None) -> None:
        self._client = client or Redis.from_url(REDIS_URL)

    def key_for(self, task_id: str) -> str:
        return f"{REDIS_STREAM_PREFIX}{task_id}"

    async def _emit(self, task_id: str, type_: str, data: str, seq: int) -> None:
        key = self.key_for(task_id)
        await self._client.xadd(
            key,
            {"type": type_, "data": data, "seq": str(seq)},
            maxlen=REDIS_STREAM_MAXLEN,
            approximate=True,
        )
        await self._client.expire(key, REDIS_STREAM_TTL_SECONDS)

    async def emit_token(self, task_id: str, data: str, seq: int) -> None:
        await self._emit(task_id, "token", data, seq)

    async def emit_done(self, task_id: str, data: str, seq: int) -> None:
        await self._emit(task_id, "done", data, seq)

    async def emit_error(self, task_id: str, data: str, seq: int) -> None:
        await self._emit(task_id, "error", data, seq)

    async def aclose(self) -> None:
        await self._client.aclose()
