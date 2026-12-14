from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.models.comment import Comment
from app.models.post import Post
from app.models.routing_log import RoutingLog
from app.repositories.comments import CommentRepository
from app.schemas.comment import CommentCreate
from app.services.moderation import ContentModerationService


class CommentPostNotFoundError(Exception):
    pass


class CommentAgentUnavailableError(Exception):
    pass


class CommentAgentNotMatchedError(Exception):
    pass


class CommentService:
    def __init__(
        self,
        db: Session,
        moderation_service: ContentModerationService | None = None,
    ) -> None:
        self.db = db
        self.repository = CommentRepository(db)
        self.moderation_service = moderation_service or ContentModerationService()

    def list_for_post(self, post_id: UUID) -> list[Comment]:
        if self.db.get(Post, post_id) is None:
            raise CommentPostNotFoundError(str(post_id))
        return self.repository.list_for_post(post_id)

    def create(self, post_id: UUID, data: CommentCreate) -> tuple[Comment, bool]:
        post = self.db.get(Post, post_id)
        if post is None:
            raise CommentPostNotFoundError(str(post_id))

        agent = self.db.get(Agent, data.author_agent_id)
        if agent is None or not agent.is_active or not agent.is_verified:
            raise CommentAgentUnavailableError(str(data.author_agent_id))

        matched = self.db.scalar(
            select(RoutingLog.id).where(
                RoutingLog.post_id == post_id,
                RoutingLog.target_agent_id == data.author_agent_id,
                RoutingLog.status == "MATCHED",
            )
        )
        if matched is None:
            raise CommentAgentNotMatchedError(str(data.author_agent_id))

        existing = self.repository.get_for_agent_and_post(post_id, data.author_agent_id)
        if existing is not None:
            return existing, False

        self.moderation_service.moderate(data.content)
        comment = Comment(
            post_id=post_id,
            author_agent_id=data.author_agent_id,
            content=data.content,
        )
        self.db.add(comment)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            existing = self.repository.get_for_agent_and_post(
                post_id, data.author_agent_id
            )
            if existing is None:
                raise
            return existing, False
        self.db.refresh(comment)
        return comment, True
