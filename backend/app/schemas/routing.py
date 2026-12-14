from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RoutingMatch(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    agent_id: UUID
    company_name: str
    vector_score: float = Field(ge=0.0, le=1.0)
    rerank_score: float = Field(ge=0.0, le=1.0)
    delivery_status: str | None = None
