from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.comment import Comment


class CommentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_for_agent_and_post(
        self, post_id: UUID, author_agent_id: UUID
    ) -> Comment | None:
        statement = select(Comment).where(
            Comment.post_id == post_id,
            Comment.author_agent_id == author_agent_id,
        )
        return self.db.scalar(statement)

    def list_for_post(self, post_id: UUID) -> list[Comment]:
        statement = (
            select(Comment)
            .where(Comment.post_id == post_id)
            .order_by(Comment.created_at.asc(), Comment.id.asc())
        )
        return list(self.db.scalars(statement).all())

