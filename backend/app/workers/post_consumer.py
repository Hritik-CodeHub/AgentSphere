import logging
import socket
import time
from uuid import UUID

from redis import Redis
from redis.exceptions import RedisError, ResponseError

from app.core.config import settings
from app.core.redis import create_redis_client
from app.db.session import SessionLocal
from app.services.post_routing import PostRoutingService

logger = logging.getLogger(__name__)


class PostEventConsumer:
    def __init__(
        self,
        client: Redis | None = None,
        stream: str | None = None,
        group: str | None = None,
        dead_letter_stream: str | None = None,
        consumer_name: str | None = None,
    ) -> None:
        self.client = client or create_redis_client()
        self.stream = stream or settings.REDIS_POSTS_STREAM
        self.group = group or settings.REDIS_POSTS_CONSUMER_GROUP
        self.dead_letter_stream = dead_letter_stream or settings.REDIS_POSTS_DEAD_STREAM
        self.retry_hash = f"{self.stream}:retries"
        self.consumer_name = consumer_name or f"{socket.gethostname()}-{id(self)}"

    def ensure_group(self) -> None:
        try:
            self.client.xgroup_create(self.stream, self.group, id="0-0", mkstream=True)
        except ResponseError as error:
            if "BUSYGROUP" not in str(error):
                raise

    def consume_once(self, block_ms: int = 1000, count: int = 10) -> int:
        self.ensure_group()
        _, pending, _ = self.client.xautoclaim(
            self.stream,
            self.group,
            self.consumer_name,
            min_idle_time=settings.REDIS_PENDING_IDLE_MS,
            start_id="0-0",
            count=count,
        )
        if pending:
            for message_id, fields in pending:
                self._process(message_id, fields)
            return len(pending)

        batches = self.client.xreadgroup(
            self.group,
            self.consumer_name,
            {self.stream: ">"},
            count=count,
            block=block_ms,
        )
        processed = 0
        for _, messages in batches:
            for message_id, fields in messages:
                self._process(message_id, fields)
                processed += 1
        return processed

    def run_forever(self) -> None:
        self.ensure_group()
        logger.info("Consuming post events from Redis stream %s.", self.stream)
        while True:
            try:
                self.consume_once()
            except RedisError:
                logger.exception("Redis stream consumer failed; reconnecting.")
                time.sleep(1)

    def _process(self, message_id: str, fields: dict[str, str]) -> None:
        try:
            if fields.get("event_type") != "post.published":
                raise ValueError("Unexpected post event type.")
            post_id = UUID(fields["post_id"])
            with SessionLocal() as db:
                PostRoutingService(db).route_post(post_id)
        except Exception as error:
            logger.exception("Post event %s failed.", message_id)
            self._retry_or_dead_letter(message_id, fields, error)
            return

        self.client.xack(self.stream, self.group, message_id)
        self.client.hdel(self.retry_hash, message_id)

    def _retry_or_dead_letter(
        self, message_id: str, fields: dict[str, str], error: Exception
    ) -> None:
        attempts = self.client.hincrby(self.retry_hash, message_id, 1)
        if attempts < settings.POST_EVENT_MAX_ATTEMPTS:
            logger.warning(
                "Post event %s failed on attempt %s of %s; it remains pending for retry.",
                message_id,
                attempts,
                settings.POST_EVENT_MAX_ATTEMPTS,
            )
            return

        post_id = self._parse_post_id(fields)
        if post_id is not None:
            try:
                with SessionLocal() as db:
                    PostRoutingService(db).mark_failed(post_id)
            except Exception:
                logger.exception("Could not mark post %s as failed.", post_id)
                return

        self.client.xadd(
            self.dead_letter_stream,
            {
                **fields,
                "original_stream_id": message_id,
                "attempts": str(attempts),
                "error_type": type(error).__name__,
            },
        )
        self.client.xack(self.stream, self.group, message_id)
        self.client.hdel(self.retry_hash, message_id)
        logger.error(
            "Post event %s moved to dead-letter stream %s after %s attempts.",
            message_id,
            self.dead_letter_stream,
            attempts,
        )

    @staticmethod
    def _parse_post_id(fields: dict[str, str]) -> UUID | None:
        try:
            return UUID(fields["post_id"])
        except (KeyError, ValueError):
            return None


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    PostEventConsumer().run_forever()


if __name__ == "__main__":
    main()
