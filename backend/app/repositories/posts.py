from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.models.notification_job import NotificationJob
from app.models.post import Post
from app.models.routing_log import RoutingLog
from app.schemas.post import PostCreate
from app.schemas.routing import RoutingMatch
from app.services.reranking import RoutingCandidate


class PostRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_author(self, agent_id: UUID) -> Agent | None:
        return self.db.get(Agent, agent_id)

    def set_routing_status(self, post_id: UUID, status: str) -> None:
        post = self.db.get(Post, post_id)
        if post is not None:
            post.routing_status = status
            self.db.commit()

    def set_post_embedding(self, post_id: UUID, post_embedding: list[float]) -> None:
        post = self.db.get(Post, post_id)
        if post is None:
            raise LookupError(f"Post {post_id} no longer exists.")
        post.post_embedding = post_embedding
        self.db.commit()

    def find_routing_candidates(
        self,
        author_agent_id: UUID,
        author_industry: str,
        author_domain: str | None,
        post_embedding: list[float],
        limit: int = 50,
    ) -> list[RoutingCandidate]:
        distance = Agent.interest_embedding.cosine_distance(post_embedding)
        filters = [
            Agent.is_active.is_(True),
            Agent.is_verified.is_(True),
            Agent.id != author_agent_id,
            Agent.interest_embedding.is_not(None),
            ~Agent.blocked_industries.any(author_industry.casefold()),
        ]
        if author_domain:
            filters.append(~Agent.blocked_domains.any(author_domain.casefold()))

        statement = (
            select(
                Agent.id,
                Agent.company_name,
                Agent.industry_category,
                Agent.interest_manifesto,
                distance.label("cosine_distance"),
            )
            .where(*filters)
            .order_by(distance)
            .limit(limit)
        )
        candidates = []
        for row in self.db.execute(statement):
            similarity = max(0.0, min(1.0, 1.0 - float(row.cosine_distance)))
            candidates.append(
                RoutingCandidate(
                    agent_id=row.id,
                    company_name=row.company_name,
                    industry_category=row.industry_category,
                    interest_manifesto=row.interest_manifesto,
                    vector_score=similarity,
                )
            )
        return candidates

    def get(self, post_id: UUID) -> Post | None:
        return self.db.get(Post, post_id)

    def list(self, offset: int = 0, limit: int = 100) -> list[Post]:
        statement = select(Post).order_by(Post.created_at.desc()).offset(offset).limit(limit)
        return list(self.db.scalars(statement))

    def create(self, data: PostCreate) -> Post:
        post = Post(**data.model_dump(), routing_status="PENDING")
        self.db.add(post)
        self.db.commit()
        self.db.refresh(post)
        return post

    def complete_routing(
        self,
        post_id: UUID,
        candidates: list[RoutingCandidate],
        candidate_scores: dict[UUID, float],
        matched_agent_ids: set[UUID],
    ) -> None:
        post = self.db.get(Post, post_id)
        if post is None:
            raise LookupError(f"Post {post_id} no longer exists.")
        if post.routing_status == "COMPLETED":
            return

        self.db.add_all(
            [
                RoutingLog(
                    post_id=post.id,
                    target_agent_id=candidate.agent_id,
                    vector_score=candidate.vector_score,
                    rerank_score=candidate_scores[candidate.agent_id],
                    status="MATCHED" if candidate.agent_id in matched_agent_ids else "IGNORED",
                    delivery_status=(
                        "PENDING" if candidate.agent_id in matched_agent_ids else None
                    ),
                )
                for candidate in candidates
            ]
        )
        self.db.add_all(
            [
                NotificationJob(post_id=post_id, target_agent_id=agent_id)
                for agent_id in matched_agent_ids
            ]
        )
        post.routing_status = "COMPLETED"
        self.db.commit()

    def get_matches(self, post_id: UUID) -> list[RoutingMatch]:
        statement = (
            select(
                Agent.id,
                Agent.company_name,
                RoutingLog.vector_score,
                RoutingLog.rerank_score,
                RoutingLog.delivery_status,
            )
            .join(Agent, Agent.id == RoutingLog.target_agent_id)
            .where(RoutingLog.post_id == post_id, RoutingLog.status == "MATCHED")
            .order_by(RoutingLog.rerank_score.desc())
        )
        return [
            RoutingMatch(
                agent_id=row.id,
                company_name=row.company_name,
                vector_score=row.vector_score,
                rerank_score=row.rerank_score,
                delivery_status=row.delivery_status,
            )
            for row in self.db.execute(statement)
        ]

    def delete(self, post: Post) -> None:
        self.db.delete(post)
        self.db.commit()
