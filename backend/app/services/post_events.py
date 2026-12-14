from datetime import datetime, timezone
from uuid import UUID

from redis import Redis
from redis.exceptions import RedisError

from app.core.config import settings
from app.core.redis import create_redis_client


class PostEventPublishError(Exception):
    pass


class PostEventPublisher:
    def __init__(self, client: Redis | None = None, stream: str | None = None) -> None:
        self.client = client or create_redis_client()
        self.stream = stream or settings.REDIS_POSTS_STREAM

    def publish_post_published(self, post_id: UUID) -> str:
        try:
            return self.client.xadd(
                self.stream,
                {
                    "event_type": "post.published",
                    "version": "1",
                    "post_id": str(post_id),
                    "occurred_at": datetime.now(timezone.utc).isoformat(),
                },
            )
        except RedisError as error:
            raise PostEventPublishError("Could not publish post.published event.") from error
