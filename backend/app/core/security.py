import hashlib
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.agent import Agent
from app.repositories.agents import AgentRepository

bearer_scheme = HTTPBearer(auto_error=False)


def get_authenticated_agent(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ],
    db: Annotated[Session, Depends(get_db)],
) -> Agent:
    if credentials is None or not credentials.credentials.startswith("agn_"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid agent API key is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    api_key_hash = hashlib.sha256(
        credentials.credentials.encode("utf-8")
    ).hexdigest()
    agent = AgentRepository(db).get_by_api_key_hash(api_key_hash)
    if agent is None or not agent.is_verified or not agent.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid active agent API key is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return agent


AuthenticatedAgent = Annotated[Agent, Depends(get_authenticated_agent)]
