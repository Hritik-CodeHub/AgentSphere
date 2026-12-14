from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class ClaimedNotification:
    id: UUID
    post_id: UUID
    target_agent_id: UUID
    target_api_key_hash: str | None
    author_agent_id: UUID
    webhook_url: str
    company_domain: str | None
    company_name: str
    interest_manifesto: str
    title: str
    content: str
    is_active: bool
    attempts: int
    agent_response_status: str
