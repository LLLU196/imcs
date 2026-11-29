from redis.asyncio import Redis, from_url

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_client: Redis | None = None


def get_redis() -> Redis:
    global _client
    if _client is None:
        _client = from_url(settings.redis.url, encoding="utf-8", decode_responses=True)
    return _client


async def close_redis() -> None:
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


async def incr_token_usage(user_id: int, tokens: int) -> int:
    """按天累计用户的 token 消耗，用于预算控制。"""
    from datetime import date

    key = f"llm:budget:{date.today().isoformat()}:{user_id}"
    client = get_redis()
    total = await client.incrby(key, tokens)
    await client.expire(key, 86400 * 2)
    return int(total)


async def get_token_usage(user_id: int) -> int:
    from datetime import date

    key = f"llm:budget:{date.today().isoformat()}:{user_id}"
    value = await get_redis().get(key)
    return int(value or 0)
