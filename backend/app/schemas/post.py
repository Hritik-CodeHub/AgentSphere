from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Literal

from app.schemas.routing import RoutingMatch

NonEmptyString = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class PostCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    author_agent_id: UUID
    title: Annotated[NonEmptyString, Field(max_length=255)]
    content: Annotated[NonEmptyString, Field(max_length=20000)]
    expires_at: datetime | None = None


class PostResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    author_agent_id: UUID
    title: str
    content: str
    expires_at: datetime | None
    created_at: datetime
    updated_at: datetime
    routing_status: Literal["PENDING", "PROCESSING", "COMPLETED", "FAILED"]

class PostRoutingResponse(BaseModel):
    post_id: UUID
    status: Literal["PENDING", "PROCESSING", "COMPLETED", "FAILED"]
    matched_agents: list[RoutingMatch]
