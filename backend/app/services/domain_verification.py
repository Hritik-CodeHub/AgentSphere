import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hmac import compare_digest
from typing import Callable

import dns.exception
import dns.resolver


class DomainVerificationUnavailable(Exception):
    pass


@dataclass(frozen=True)
class VerificationChallenge:
    dns_txt_name: str
    dns_txt_value: str
    token_hash: str
    expires_at: datetime


class DomainVerificationService:
    def __init__(
        self,
        resolve_txt: Callable[[str], list[str]] | None = None,
    ) -> None:
        self.resolve_txt = resolve_txt or self._resolve_txt

    @staticmethod
    def create_challenge(domain: str, ttl_seconds: int) -> VerificationChallenge:
        token = f"ai-agent-network-verification={secrets.token_urlsafe(32)}"
        return VerificationChallenge(
            dns_txt_name=f"_ai-agent-network-verification.{domain}.",
            dns_txt_value=token,
            token_hash=hashlib.sha256(token.encode("utf-8")).hexdigest(),
            expires_at=datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds),
        )

    def is_verified(self, domain: str, expected_hash: str) -> bool:
        try:
            values = self.resolve_txt(f"_ai-agent-network-verification.{domain}.")
        except dns.exception.DNSException as error:
            raise DomainVerificationUnavailable from error
        return any(
            compare_digest(
                hashlib.sha256(value.encode("utf-8")).hexdigest(), expected_hash
            )
            for value in values
        )

    @staticmethod
    def _resolve_txt(record_name: str) -> list[str]:
        try:
            answers = dns.resolver.resolve(record_name, "TXT", lifetime=3.0)
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            return []
        except dns.exception.DNSException:
            raise

        values: list[str] = []
        for answer in answers:
            values.append(b"".join(answer.strings).decode("utf-8"))
        return values
