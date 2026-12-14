from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.schemas.agent import AgentRegistration, AgentUpdate


class AgentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, agent_id: UUID) -> Agent | None:
        return self.db.get(Agent, agent_id)

    def get_by_company_name(self, company_name: str) -> Agent | None:
        statement = select(Agent).where(func.lower(Agent.company_name) == company_name.lower())
        return self.db.scalar(statement)

    def get_by_api_key_hash(self, api_key_hash: str) -> Agent | None:
        statement = select(Agent).where(Agent.api_key_hash == api_key_hash)
        return self.db.scalar(statement)

    def list(self, offset: int = 0, limit: int = 100) -> list[Agent]:
        statement = select(Agent).order_by(Agent.created_at.desc()).offset(offset).limit(limit)
        return list(self.db.scalars(statement))

    def create(
        self,
        data: AgentRegistration,
        verification_token_hash: str,
        verification_expires_at: datetime,
    ) -> Agent:
        values = data.model_dump()
        values["webhook_url"] = str(data.webhook_url)
        agent = Agent(
            **values,
            is_active=False,
            is_verified=False,
            trust_score=0.5,
            interest_embedding=None,
            verification_token_hash=verification_token_hash,
            verification_expires_at=verification_expires_at,
        )
        self.db.add(agent)
        self.db.commit()
        self.db.refresh(agent)
        return agent

    def set_verification_challenge(
        self, agent: Agent, token_hash: str, expires_at: datetime
    ) -> None:
        agent.verification_token_hash = token_hash
        agent.verification_expires_at = expires_at
        self.db.commit()

    def verify_and_activate(
        self,
        agent: Agent,
        api_key_hash: str,
        interest_embedding: list[float],
    ) -> Agent:
        agent.api_key_hash = api_key_hash
        agent.is_verified = True
        agent.is_active = True
        agent.interest_embedding = interest_embedding
        agent.verification_token_hash = None
        agent.verification_expires_at = None
        self.db.commit()
        self.db.refresh(agent)
        return agent

    def rotate_api_key(self, agent: Agent, api_key_hash: str) -> None:
        agent.api_key_hash = api_key_hash
        self.db.commit()

    def update(
        self, agent: Agent, data: AgentUpdate, interest_embedding: list[float]
    ) -> Agent:
        values = data.model_dump()
        values["webhook_url"] = str(data.webhook_url)
        for field, value in values.items():
            setattr(agent, field, value)
        agent.interest_embedding = interest_embedding
        self.db.commit()
        self.db.refresh(agent)
        return agent

    def delete(self, agent: Agent) -> None:
        self.db.delete(agent)
        self.db.commit()
