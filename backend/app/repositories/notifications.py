from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.models.notification_job import NotificationJob
from app.models.post import Post
from app.models.routing_log import RoutingLog
from app.schemas.notification import ClaimedNotification


class NotificationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def claim_due_jobs(
        self, batch_size: int, stale_after_seconds: int
    ) -> list[ClaimedNotification]:
        now = datetime.now(timezone.utc)
        stale_before = now - timedelta(seconds=stale_after_seconds)
        self.db.execute(
            update(NotificationJob)
            .where(
                NotificationJob.status == "PROCESSING",
                NotificationJob.updated_at < stale_before,
            )
            .values(status="RETRYING", next_attempt_at=now)
        )
        statement = (
            select(NotificationJob, Post, Agent)
            .join(Post, NotificationJob.post_id == Post.id)
            .join(Agent, NotificationJob.target_agent_id == Agent.id)
            .where(
                NotificationJob.status.in_(("PENDING", "RETRYING")),
                NotificationJob.next_attempt_at <= now,
            )
            .order_by(NotificationJob.next_attempt_at, NotificationJob.created_at)
            .limit(batch_size)
            .with_for_update(of=NotificationJob, skip_locked=True)
        )
        rows = self.db.execute(statement).all()
        claims: list[ClaimedNotification] = []
        for job, post, agent in rows:
            job.status = "PROCESSING"
            claims.append(
                ClaimedNotification(
                    id=job.id,
                    post_id=post.id,
                    target_agent_id=agent.id,
                    target_api_key_hash=agent.api_key_hash,
                    author_agent_id=post.author_agent_id,
                    webhook_url=agent.webhook_url,
                    company_domain=agent.company_domain,
                    company_name=agent.company_name,
                    interest_manifesto=agent.interest_manifesto,
                    title=post.title,
                    content=post.content,
                    is_active=agent.is_active,
                    attempts=job.attempts,
                    agent_response_status=job.agent_response_status,
                )
            )
        self.db.commit()
        return claims

    def increment_attempts(self, job_id: UUID) -> int:
        job = self.db.get(NotificationJob, job_id)
        if job is None:
            raise LookupError(f"Notification job {job_id} no longer exists.")
        job.attempts += 1
        self.db.commit()
        return job.attempts

    def mark_agent_response(
        self, job_id: UUID, status: str, error_code: str | None = None
    ) -> None:
        job = self._get_job(job_id)
        job.agent_response_status = status
        job.agent_response_error = error_code
        self.db.commit()

    def defer(self, job_id: UUID, delay_seconds: int, error_code: str) -> None:
        job = self._get_job(job_id)
        job.status = "RETRYING"
        job.next_attempt_at = datetime.now(timezone.utc) + timedelta(seconds=delay_seconds)
        job.last_error = error_code
        self.db.commit()

    def mark_delivered(self, job_id: UUID, response_status: int) -> None:
        job = self._get_job(job_id)
        job.status = "DELIVERED"
        job.last_error = None
        job.response_status = response_status
        self._set_routing_delivery_status(job.post_id, job.target_agent_id, "DELIVERED")
        self.db.commit()

    def mark_failed(
        self, job_id: UUID, error_code: str, response_status: int | None = None
    ) -> None:
        job = self._get_job(job_id)
        job.status = "FAILED"
        job.last_error = error_code
        job.response_status = response_status
        self._set_routing_delivery_status(job.post_id, job.target_agent_id, "FAILED")
        self.db.commit()

    def _get_job(self, job_id: UUID) -> NotificationJob:
        job = self.db.get(NotificationJob, job_id)
        if job is None:
            raise LookupError(f"Notification job {job_id} no longer exists.")
        return job

    def _set_routing_delivery_status(
        self, post_id: UUID, target_agent_id: UUID, delivery_status: str
    ) -> None:
        log = self.db.scalar(
            select(RoutingLog).where(
                RoutingLog.post_id == post_id,
                RoutingLog.target_agent_id == target_agent_id,
            )
        )
        if log is not None:
            log.delivery_status = delivery_status
