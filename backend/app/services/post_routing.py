from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.repositories.posts import PostRepository
from app.schemas.routing import RoutingMatch
from app.services.embeddings import EmbeddingService
from app.services.reranking import RerankingService, select_matches


class PostRoutingError(Exception):
    pass


class PostRoutingService:
    def __init__(
        self,
        db: Session,
        embedding_service: EmbeddingService | None = None,
        reranking_service: RerankingService | None = None,
    ) -> None:
        self.repository = PostRepository(db)
        self.embedding_service = embedding_service or EmbeddingService()
        self.reranking_service = reranking_service or RerankingService()

    def route_post(self, post_id: UUID) -> list[RoutingMatch]:
        post = self.repository.get(post_id)
        if post is None or post.routing_status == "COMPLETED":
            return self.repository.get_matches(post_id) if post is not None else []

        author = self.repository.get_author(post.author_agent_id)
        if author is None:
            raise PostRoutingError("Publishing agent no longer exists.")

        title = post.title
        content = post.content
        author_id = author.id
        author_industry = author.industry_category
        author_domain = author.company_domain
        post_embedding = post.post_embedding
        post.routing_status = "PROCESSING"
        self.repository.db.commit()

        if post_embedding is None:
            post_embedding = self.embedding_service.embed_text(f"{title}\n\n{content}")
            self.repository.set_post_embedding(post_id, post_embedding)

        candidates = self.repository.find_routing_candidates(
            author_id, author_industry, author_domain, post_embedding
        )
        self.repository.db.rollback()
        candidate_scores = self.reranking_service.rerank(title, content, candidates)
        matches = select_matches(candidates, candidate_scores)
        matched_agent_ids = {match.agent_id for match in matches}

        try:
            self.repository.complete_routing(
                post_id,
                candidates,
                candidate_scores,
                matched_agent_ids,
            )
        except IntegrityError:
            self.repository.db.rollback()
            refreshed_post = self.repository.get(post_id)
            if refreshed_post is None or refreshed_post.routing_status != "COMPLETED":
                raise
            return self.repository.get_matches(post_id)
        return matches

    def mark_failed(self, post_id: UUID) -> None:
        self.repository.set_routing_status(post_id, "FAILED")
