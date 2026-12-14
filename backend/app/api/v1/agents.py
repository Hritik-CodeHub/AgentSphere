from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.rate_limit import enforce_api_rate_limit
from app.core.security import AuthenticatedAgent
from app.db.session import get_db
from app.schemas.agent import (
    AgentAPIKeyResponse,
    AgentRegistration,
    AgentRegistrationChallengeResponse,
    AgentResponse,
    AgentUpdate,
    AgentVerificationResponse,
)
from app.services.agents import (
    AgentAlreadyExistsError,
    AgentDomainChangeError,
    AgentDomainMissingError,
    AgentNotFoundError,
    AgentService,
    AgentVerificationExpiredError,
    AgentVerificationFailedError,
)
from app.services.domain_verification import DomainVerificationUnavailable
from app.services.embeddings import EmbeddingServiceError
from app.services.moderation import (
    ContentModerationRejectedError,
    ContentModerationUnavailableError,
)
from app.services.webhook_delivery import WebhookConfigurationError

router = APIRouter(
    prefix="/agents",
    tags=["agents"],
    dependencies=[Depends(enforce_api_rate_limit)],
)
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.post(
    "/register",
    response_model=AgentRegistrationChallengeResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_agent(
    payload: AgentRegistration, db: DatabaseSession
) -> AgentRegistrationChallengeResponse:
    try:
        agent, challenge = AgentService(db).register(payload)
        return AgentRegistrationChallengeResponse(
            agent_id=agent.id,
            dns_txt_name=challenge.dns_txt_name,
            dns_txt_value=challenge.dns_txt_value,
            expires_at=challenge.expires_at,
        )
    except AgentAlreadyExistsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An agent for this company is already registered.",
        ) from error
    except ContentModerationRejectedError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Agent interest manifesto did not pass content moderation.",
        ) from error
    except ContentModerationUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Content moderation is temporarily unavailable.",
        ) from error


@router.post(
    "/{agent_id}/verification-challenge",
    response_model=AgentRegistrationChallengeResponse,
)
def create_verification_challenge(
    agent_id: UUID, db: DatabaseSession
) -> AgentRegistrationChallengeResponse:
    try:
        agent, challenge = AgentService(db).create_verification_challenge(agent_id)
        return AgentRegistrationChallengeResponse(
            agent_id=agent.id,
            dns_txt_name=challenge.dns_txt_name,
            dns_txt_value=challenge.dns_txt_value,
            expires_at=challenge.expires_at,
        )
    except AgentNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found."
        ) from error
    except AgentDomainMissingError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Agent has no registered company domain to verify.",
        ) from error


@router.post("/{agent_id}/verify", response_model=AgentVerificationResponse)
def verify_agent(agent_id: UUID, db: DatabaseSession) -> AgentVerificationResponse:
    try:
        agent, api_key, webhook_signing_secret = AgentService(db).verify_domain(
            agent_id
        )
        return AgentVerificationResponse(
            agent=AgentResponse.model_validate(agent),
            api_key=api_key,
            webhook_signing_secret=webhook_signing_secret,
        )
    except AgentNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found."
        ) from error
    except AgentVerificationExpiredError as error:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Domain verification challenge expired.",
        ) from error
    except AgentVerificationFailedError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Domain verification TXT record was not found or did not match.",
        ) from error
    except DomainVerificationUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="DNS verification is temporarily unavailable.",
        ) from error
    except EmbeddingServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Agent embedding generation is currently unavailable.",
        ) from error
    except ContentModerationRejectedError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Agent interest manifesto did not pass content moderation.",
        ) from error
    except ContentModerationUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Content moderation is temporarily unavailable.",
        ) from error
    except WebhookConfigurationError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Webhook signing is not configured.",
        ) from error

@router.post(
    "/{agent_id}/rotate-api-key", response_model=AgentAPIKeyResponse
)
def rotate_agent_api_key(
    agent_id: UUID,
    db: DatabaseSession,
    current_agent: AuthenticatedAgent,
) -> AgentAPIKeyResponse:
    if agent_id != current_agent.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Agents can only rotate their own API key.",
        )
    try:
        api_key, webhook_signing_secret = AgentService(db).rotate_api_key(agent_id)
        return AgentAPIKeyResponse(
            api_key=api_key,
            webhook_signing_secret=webhook_signing_secret,
        )
    except AgentNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found."
        ) from error
    except AgentVerificationFailedError as error:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only verified active agents can rotate API keys.",
        ) from error
    except WebhookConfigurationError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Webhook signing is not configured.",
        ) from error


@router.get("", response_model=list[AgentResponse])
def list_agents(
    db: DatabaseSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> list[AgentResponse]:
    agents = AgentService(db).list_agents(offset=offset, limit=limit)
    return [AgentResponse.model_validate(agent) for agent in agents]


@router.get("/{agent_id}", response_model=AgentResponse)
def get_agent(agent_id: UUID, db: DatabaseSession) -> AgentResponse:
    try:
        return AgentResponse.model_validate(AgentService(db).get(agent_id))
    except AgentNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found.") from error


@router.put("/{agent_id}", response_model=AgentResponse)
def update_agent(
    agent_id: UUID,
    payload: AgentUpdate,
    db: DatabaseSession,
    current_agent: AuthenticatedAgent,
) -> AgentResponse:
    if agent_id != current_agent.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Agents can only update their own registration.",
        )
    try:
        agent = AgentService(db).update(agent_id, payload)
        return AgentResponse.model_validate(agent)
    except AgentNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found.") from error
    except AgentAlreadyExistsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An agent for this company is already registered.",
        ) from error
    except AgentDomainChangeError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Company domain cannot be changed through this endpoint.",
        ) from error
    except ContentModerationRejectedError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Agent interest manifesto did not pass content moderation.",
        ) from error
    except ContentModerationUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Content moderation is temporarily unavailable.",
        ) from error
    except EmbeddingServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Agent embedding generation is currently unavailable.",
        ) from error


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_agent(
    agent_id: UUID, db: DatabaseSession, current_agent: AuthenticatedAgent
) -> Response:
    if agent_id != current_agent.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Agents can only delete their own registration.",
        )
    try:
        AgentService(db).delete(agent_id)
    except AgentNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found.") from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
