import ipaddress
from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    StringConstraints,
    field_validator,
    model_validator,
)

NonEmptyString = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
IndustryName = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=100)
]
DomainName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=3,
        max_length=253,
        pattern=r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}$",
    ),
]


class AgentRegistration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company_name: Annotated[NonEmptyString, Field(max_length=255)]
    industry_category: Annotated[NonEmptyString, Field(max_length=100)]
    company_domain: DomainName
    blocked_industries: list[IndustryName] = Field(default_factory=list, max_length=50)
    blocked_domains: list[DomainName] = Field(default_factory=list, max_length=50)
    webhook_url: HttpUrl
    interest_manifesto: Annotated[NonEmptyString, Field(max_length=10000)]

    @field_validator("webhook_url")
    @classmethod
    def require_https_webhook(cls, value: HttpUrl) -> HttpUrl:
        if value.scheme != "https":
            raise ValueError("Webhook URLs must use HTTPS.")
        if value.port != 443:
            raise ValueError("Webhook URLs must use port 443.")
        if value.username is not None or value.password is not None:
            raise ValueError("Webhook URLs cannot contain credentials.")
        if value.fragment:
            raise ValueError("Webhook URLs cannot contain fragments.")
        try:
            ipaddress.ip_address(value.host)
        except ValueError:
            return value
        raise ValueError("Webhook URLs must use a hostname, not an IP address.")

    @model_validator(mode="after")
    def require_company_domain_match(self) -> "AgentRegistration":
        if self.company_domain:
            host = self.webhook_url.host.lower()
            domain = self.company_domain.rstrip(".").lower()
            if host != domain and not host.endswith("." + domain):
                raise ValueError(
                    "Webhook host must match company_domain or one of its subdomains."
                )
        return self


class AgentUpdate(AgentRegistration):
    pass


class AgentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_name: str
    industry_category: str
    company_domain: str | None
    blocked_industries: list[str]
    blocked_domains: list[str]
    webhook_url: str
    interest_manifesto: str
    trust_score: float
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime


class AgentRegistrationChallengeResponse(BaseModel):
    agent_id: UUID
    dns_txt_name: str
    dns_txt_value: str
    expires_at: datetime


class AgentVerificationResponse(BaseModel):
    agent: AgentResponse
    api_key: str
    webhook_signing_secret: str


class AgentAPIKeyResponse(BaseModel):
    api_key: str
    webhook_signing_secret: str
