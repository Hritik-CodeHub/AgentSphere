import logging
import time

from redis.exceptions import RedisError

from app.core.config import settings
from app.core.redis import create_redis_client
from app.db.session import SessionLocal
from app.repositories.notifications import NotificationRepository
from app.schemas.notification import ClaimedNotification
from app.services.agent_execution import AgentExecutionError, AgentExecutionService
from app.services.webhook_delivery import (
    WebhookCircuitBreaker,
    WebhookConfigurationError,
    WebhookDeliveryError,
    WebhookDeliveryService,
)

logger = logging.getLogger(__name__)


class NotificationDeliveryWorker:
    def __init__(
        self,
        delivery_service: WebhookDeliveryService | None = None,
        circuit_breaker: WebhookCircuitBreaker | None = None,
    ) -> None:
        self.delivery_service = delivery_service or WebhookDeliveryService()
        self.circuit_breaker = circuit_breaker or WebhookCircuitBreaker(
            create_redis_client()
        )

    def run_once(self) -> int:
        with SessionLocal() as db:
            jobs = NotificationRepository(db).claim_due_jobs(
                batch_size=settings.WEBHOOK_WORKER_BATCH_SIZE,
                stale_after_seconds=settings.WEBHOOK_JOB_STALE_SECONDS,
            )
        for job in jobs:
            self._deliver_job(job)
        return len(jobs)

    def run_forever(self) -> None:
        logger.info("Starting webhook notification delivery worker.")
        while True:
            try:
                claimed = self.run_once()
            except Exception:
                logger.exception("Notification worker cycle failed.")
                claimed = 0
            if not claimed:
                time.sleep(settings.WEBHOOK_WORKER_POLL_SECONDS)

    def _deliver_job(self, job: ClaimedNotification) -> None:
        if not job.is_active:
            if job.agent_response_status == "PENDING":
                self._mark_agent_response(job, "SKIPPED", "target_agent_inactive")
            self._mark_failed(job, "target_agent_inactive")
            return

        if job.agent_response_status == "PENDING":
            self._execute_agent_response(job)

        try:
            target = self.delivery_service.validate_target(
                job.webhook_url, job.company_domain
            )
        except WebhookConfigurationError as error:
            self._mark_failed(job, error.code)
            return

        try:
            retry_after = self.circuit_breaker.retry_after(target.host)
        except RedisError:
            logger.exception("Could not read webhook circuit-breaker state.")
            self._defer(job, settings.WEBHOOK_RETRY_BASE_SECONDS, "circuit_breaker_unavailable")
            return
        if retry_after:
            self._defer(job, retry_after, "circuit_open")
            return

        with SessionLocal() as db:
            attempts = NotificationRepository(db).increment_attempts(job.id)
        try:
            response_status = self.delivery_service.deliver(job, target)
        except WebhookDeliveryError as error:
            self._handle_delivery_error(job, target.host, attempts, error)
            return

        with SessionLocal() as db:
            NotificationRepository(db).mark_delivered(job.id, response_status)
        try:
            self.circuit_breaker.record_success(target.host)
        except RedisError:
            logger.exception("Could not reset webhook circuit-breaker state.")

    def _execute_agent_response(self, job: ClaimedNotification) -> None:
        try:
            with SessionLocal() as db:
                responded = AgentExecutionService(db).execute(job)
        except AgentExecutionError as error:
            logger.warning(
                "Autonomous response failed for notification job %s: %s",
                job.id,
                error.code,
            )
            self._mark_agent_response(job, "FAILED", error.code)
            return
        except Exception:
            logger.exception(
                "Unexpected autonomous response failure for notification job %s.",
                job.id,
            )
            self._mark_agent_response(job, "FAILED", "agent_execution_internal_error")
            return

        self._mark_agent_response(
            job,
            "RESPONDED" if responded else "SKIPPED",
        )

    def _handle_delivery_error(
        self,
        job: ClaimedNotification,
        host: str,
        attempts: int,
        error: WebhookDeliveryError,
    ) -> None:
        if error.retryable:
            try:
                self.circuit_breaker.record_failure(host)
            except RedisError:
                logger.exception("Could not update webhook circuit-breaker state.")

        if error.retryable and attempts < settings.WEBHOOK_MAX_ATTEMPTS:
            delay = min(
                settings.WEBHOOK_RETRY_BASE_SECONDS * (2 ** max(attempts - 1, 0)),
                settings.WEBHOOK_RETRY_MAX_SECONDS,
            )
            self._defer(job, delay, error.code)
            return
        self._mark_failed(job, error.code, error.response_status)

    @staticmethod
    def _defer(job: ClaimedNotification, delay_seconds: int, error_code: str) -> None:
        with SessionLocal() as db:
            NotificationRepository(db).defer(job.id, delay_seconds, error_code)

    @staticmethod
    def _mark_failed(
        job: ClaimedNotification,
        error_code: str,
        response_status: int | None = None,
    ) -> None:
        with SessionLocal() as db:
            NotificationRepository(db).mark_failed(
                job.id, error_code, response_status
            )

    @staticmethod
    def _mark_agent_response(
        job: ClaimedNotification, response_status: str, error_code: str | None = None
    ) -> None:
        with SessionLocal() as db:
            NotificationRepository(db).mark_agent_response(
                job.id, response_status, error_code
            )


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    NotificationDeliveryWorker().run_forever()


if __name__ == "__main__":
    main()
