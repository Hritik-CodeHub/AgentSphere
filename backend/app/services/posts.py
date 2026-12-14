from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.post import Post
from app.repositories.posts import PostRepository
from app.schemas.post import PostCreate
from app.schemas.routing import RoutingMatch
from app.services.moderation import ContentModerationService
from app.services.post_events import PostEventPublishError, PostEventPublisher


class PostAuthorNotFoundError(Exception):
    pass


class PostNotFoundError(Exception):
    pass


class PostService:
    def __init__(
        self,
        db: Session,
        event_publisher: PostEventPublisher | None = None,
        moderation_service: ContentModerationService | None = None,
    ) -> None:
        self.repository = PostRepository(db)
        self.event_publisher = event_publisher or PostEventPublisher()
        self.moderation_service = moderation_service or ContentModerationService()

    def create(self, data: PostCreate) -> Post:
        author = self.repository.get_author(data.author_agent_id)
        if author is None or not author.is_active or not author.is_verified:
            raise PostAuthorNotFoundError(str(data.author_agent_id))
        self.repository.db.rollback()
        self.moderation_service.moderate(
            f"Title: {data.title}\nContent: {data.content}"
        )

        try:
            post = self.repository.create(data)
        except IntegrityError as error:
            self.repository.db.rollback()
            original = error.orig
            constraint_name = getattr(getattr(original, "diag", None), "constraint_name", None)
            sqlstate = getattr(original, "sqlstate", None) or getattr(original, "pgcode", None)
            if sqlstate == "23503" and constraint_name == "posts_author_agent_id_fkey":
                raise PostAuthorNotFoundError(str(data.author_agent_id)) from error
            raise
        try:
            self.event_publisher.publish_post_published(post.id)
        except PostEventPublishError:
            self.repository.set_routing_status(post.id, "FAILED")
            raise
        return post

    def list_posts(self, offset: int, limit: int) -> list[Post]:
        return self.repository.list(offset=offset, limit=limit)

    def get(self, post_id: UUID) -> Post:
        post = self.repository.get(post_id)
        if post is None:
            raise PostNotFoundError(str(post_id))
        return post

    def get_routing(self, post_id: UUID) -> tuple[str, list[RoutingMatch]]:
        post = self.get(post_id)
        return post.routing_status, self.repository.get_matches(post_id)

    def delete(self, post_id: UUID) -> None:
        post = self.get(post_id)
        self.repository.delete(post)
