import hashlib
import logging
import time

from fastapi import HTTPException, Request, status
from redis.exceptions import RedisError

from app.core.config import settings
from app.core.redis import create_redis_client

logger = logging.getLogger(__name__)

_INCREMENT_WITH_EXPIRY = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return count
"""


def enforce_api_rate_limit(request: Request) -> None:
    source = request.client.host if request.client is not None else "unknown"
    source_hash = hashlib.sha256(source.encode("utf-8")).hexdigest()
    window_seconds = 60
    bucket = int(time.time()) // window_seconds

    if request.url.path.endswith(("/register", "/verification-challenge", "/verify")):
        limit = settings.API_RATE_LIMIT_REGISTRATION_PER_MINUTE
        scope = "enrollment"
    elif request.method in {"GET", "HEAD"}:
        limit = settings.API_RATE_LIMIT_READ_PER_MINUTE
        scope = "read"
    else:
        limit = settings.API_RATE_LIMIT_WRITE_PER_MINUTE
        scope = "write"

    redis_key = f"api-rate:{scope}:{source_hash}:{bucket}"
    try:
        count = int(
            create_redis_client().eval(
                _INCREMENT_WITH_EXPIRY, 1, redis_key, window_seconds + 1
            )
        )
    except RedisError as error:
        logger.exception("API rate limiter is unavailable.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Rate limiting is temporarily unavailable.",
        ) from error

    if count > limit:
        retry_after = window_seconds - int(time.time()) % window_seconds
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="API rate limit exceeded.",
            headers={"Retry-After": str(retry_after)},
        )
