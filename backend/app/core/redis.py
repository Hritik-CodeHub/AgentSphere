from functools import lru_cache

from redis import Redis

from app.core.config import settings


@lru_cache(maxsize=1)
def create_redis_client() -> Redis:
    return Redis.from_url(
        settings.REDIS_URL.get_secret_value(),
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=5,
    )
