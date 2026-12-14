import hashlib
import secrets
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.agent import Agent
from app.repositories.agents import AgentRepository
from app.schemas.agent import AgentRegistration, AgentUpdate
from app.services.embeddings import EmbeddingService
from app.services.domain_verification import (
    DomainVerificationService,
    DomainVerificationUnavailable,
    VerificationChallenge,
)
from app.services.moderation import ContentModerationService
from app.services.webhook_delivery import WebhookConfigurationError, WebhookDeliveryService


class AgentAlreadyExistsError(Exception):
    pass


class AgentNotFoundError(Exception):
    pass


class AgentVerificationFailedError(Exception):
    pass


class AgentVerificationExpiredError(Exception):
    pass


class AgentDomainChangeError(Exception):
    pass


class AgentDomainMissingError(Exception):
    pass


class AgentService:
    def __init__(
        self,
        db: Session,
        embedding_service: EmbeddingService | None = None,
        moderation_service: ContentModerationService | None = None,
        verification_service: DomainVerificationService | None = None,
    ) -> None:
        self.repository = AgentRepository(db)
        self.embedding_service = embedding_service or EmbeddingService()
        self.moderation_service = moderation_service or ContentModerationService()
        self.verification_service = verification_service or DomainVerificationService()

    def register(self, data: AgentRegistration) -> tuple[Agent, VerificationChallenge]:
        if self.repository.get_by_company_name(data.company_name):
            raise AgentAlreadyExistsError(data.company_name)
        self.moderation_service.moderate(data.interest_manifesto)
        challenge = self._new_challenge(data.company_domain)
        try:
            agent = self.repository.create(
                data, challenge.token_hash, challenge.expires_at
            )
            return agent, challenge
        except IntegrityError as error:
            self.repository.db.rollback()
            original = error.orig
            if getattr(original, "sqlstate", None) == "23505" or getattr(original, "pgcode", None) == "23505":
                raise AgentAlreadyExistsError(data.company_name) from error
            raise

    def create_verification_challenge(self, agent_id: UUID) -> tuple[Agent, VerificationChallenge]:
        agent = self.get(agent_id)
        if not agent.company_domain:
            raise AgentDomainMissingError(str(agent_id))
        challenge = self._new_challenge(agent.company_domain)
        self.repository.set_verification_challenge(
            agent, challenge.token_hash, challenge.expires_at
        )
        return agent, challenge

    def verify_domain(self, agent_id: UUID) -> tuple[Agent, str, str]:
        agent = self.get(agent_id)
        if (
            not agent.company_domain
            or not agent.verification_token_hash
            or not agent.verification_expires_at
        ):
            raise AgentVerificationFailedError(str(agent_id))
        if agent.verification_expires_at <= datetime.now(timezone.utc):
            raise AgentVerificationExpiredError(str(agent_id))
        try:
            verified = self.verification_service.is_verified(
                agent.company_domain, agent.verification_token_hash
            )
        except DomainVerificationUnavailable:
            raise
        if not verified:
            raise AgentVerificationFailedError(str(agent_id))

        master_secret = self._webhook_master_secret()
        self.moderation_service.moderate(agent.interest_manifesto)
        interest_embedding = agent.interest_embedding
        if interest_embedding is None:
            interest_embedding = self.embedding_service.embed_text(
                agent.interest_manifesto
            )
        api_key = "agn_" + secrets.token_urlsafe(32)
        api_key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()
        webhook_signing_secret = WebhookDeliveryService.derive_agent_secret(
            agent.id, api_key_hash, master_secret
        )
        return (
            self.repository.verify_and_activate(agent, api_key_hash, interest_embedding),
            api_key,
            webhook_signing_secret,
        )

    def rotate_api_key(self, agent_id: UUID) -> tuple[str, str]:
        agent = self.get(agent_id)
        if not agent.is_verified or not agent.is_active:
            raise AgentVerificationFailedError(str(agent_id))
        master_secret = self._webhook_master_secret()
        api_key = "agn_" + secrets.token_urlsafe(32)
        api_key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()
        webhook_signing_secret = WebhookDeliveryService.derive_agent_secret(
            agent.id, api_key_hash, master_secret
        )
        self.repository.rotate_api_key(agent, api_key_hash)
        return api_key, webhook_signing_secret

    def list_agents(self, offset: int, limit: int) -> list[Agent]:
        return self.repository.list(offset=offset, limit=limit)

    def get(self, agent_id: UUID) -> Agent:
        agent = self.repository.get(agent_id)
        if agent is None:
            raise AgentNotFoundError(str(agent_id))
        return agent

    def update(self, agent_id: UUID, data: AgentUpdate) -> Agent:
        agent = self.get(agent_id)
        if data.company_domain != agent.company_domain:
            raise AgentDomainChangeError(str(agent_id))
        duplicate = self.repository.get_by_company_name(data.company_name)
        if duplicate is not None and duplicate.id != agent.id:
            raise AgentAlreadyExistsError(data.company_name)
        interest_embedding = agent.interest_embedding
        if interest_embedding is None or data.interest_manifesto != agent.interest_manifesto:
            self.moderation_service.moderate(data.interest_manifesto)
            interest_embedding = self.embedding_service.embed_text(data.interest_manifesto)
        try:
            return self.repository.update(agent, data, interest_embedding)
        except IntegrityError as error:
            self.repository.db.rollback()
            original = error.orig
            if getattr(original, "sqlstate", None) == "23505" or getattr(original, "pgcode", None) == "23505":
                raise AgentAlreadyExistsError(data.company_name) from error
            raise

    def delete(self, agent_id: UUID) -> None:
        agent = self.get(agent_id)
        self.repository.delete(agent)

    @staticmethod
    def _new_challenge(domain: str) -> VerificationChallenge:
        return DomainVerificationService.create_challenge(
            domain, settings.AGENT_VERIFICATION_TTL_SECONDS
        )

    @staticmethod
    def _webhook_master_secret() -> str:
        master_secret = settings.WEBHOOK_SIGNING_SECRET
        if (
            master_secret is None
            or len(master_secret.get_secret_value().encode("utf-8")) < 32
        ):
            raise WebhookConfigurationError("signing_secret_not_configured")
        return master_secret.get_secret_value()
