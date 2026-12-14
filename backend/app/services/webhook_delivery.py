import hashlib
import hmac
import http.client
import ipaddress
import json
import socket
import ssl
import time
from dataclasses import dataclass
from urllib.parse import urlsplit
from uuid import UUID

from redis import Redis

from app.core.config import settings
from app.schemas.notification import ClaimedNotification


class WebhookDeliveryError(Exception):
    def __init__(
        self, code: str, retryable: bool, response_status: int | None = None
    ) -> None:
        super().__init__(code)
        self.code = code
        self.retryable = retryable
        self.response_status = response_status


class WebhookConfigurationError(WebhookDeliveryError):
    def __init__(self, code: str) -> None:
        super().__init__(code, retryable=False)


@dataclass(frozen=True)
class WebhookTarget:
    host: str
    request_target: str


class WebhookDeliveryService:
    def __init__(self, signing_secret: str | None = None) -> None:
        configured_secret = settings.WEBHOOK_SIGNING_SECRET
        secret = signing_secret
        if secret is None and configured_secret is not None:
            secret = configured_secret.get_secret_value()
        if secret is None or len(secret.encode("utf-8")) < 32:
            raise WebhookConfigurationError("signing_secret_not_configured")
        self.signing_secret = secret

    @staticmethod
    def derive_agent_secret(
        agent_id: UUID, api_key_hash: str | None, master_secret: str
    ) -> str:
        if api_key_hash is None or len(master_secret.encode("utf-8")) < 32:
            raise WebhookConfigurationError("agent_webhook_secret_unavailable")
        context = (
            b"ai-agent-network:webhook:v1:"
            + agent_id.bytes
            + b":"
            + api_key_hash.encode("ascii")
        )
        return hmac.new(
            master_secret.encode("utf-8"), context, hashlib.sha256
        ).hexdigest()

    @staticmethod
    def validate_target(
        webhook_url: str, company_domain: str | None
    ) -> WebhookTarget:
        if not company_domain:
            raise WebhookConfigurationError("company_domain_required")
        parsed = urlsplit(webhook_url)
        host = (parsed.hostname or "").rstrip(".").lower()
        company_domain = company_domain.rstrip(".").lower()

        try:
            port = parsed.port
        except ValueError as error:
            raise WebhookConfigurationError("invalid_webhook_port") from error
        try:
            ipaddress.ip_address(host)
        except ValueError:
            pass
        else:
            raise WebhookConfigurationError("webhook_ip_literals_not_allowed")

        if parsed.scheme != "https" or port not in (None, 443):
            raise WebhookConfigurationError("https_port_443_required")
        if parsed.username is not None or parsed.password is not None or parsed.fragment:
            raise WebhookConfigurationError("webhook_url_credentials_or_fragment_not_allowed")
        if host != company_domain and not host.endswith("." + company_domain):
            raise WebhookConfigurationError("webhook_host_outside_company_domain")

        request_target = parsed.path or "/"
        if parsed.query:
            request_target += "?" + parsed.query
        return WebhookTarget(host=host, request_target=request_target)

    def deliver(
        self, job: ClaimedNotification, target: WebhookTarget
    ) -> int:
        addresses = self._resolve_public_addresses(target.host)
        payload = {
            "event": "post.matched",
            "notification_id": str(job.id),
            "post_id": str(job.post_id),
            "author_agent_id": str(job.author_agent_id),
            "target_agent_id": str(job.target_agent_id),
            "title": job.title,
            "content": job.content,
        }
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode(
            "utf-8"
        )
        timestamp = str(int(time.time()))
        agent_secret = self.derive_agent_secret(
            job.target_agent_id, job.target_api_key_hash, self.signing_secret
        )
        signature = self.sign(timestamp, body, agent_secret)
        headers = {
            "Content-Type": "application/json",
            "X-Agent-Network-Timestamp": timestamp,
            "X-Agent-Network-Event-ID": str(job.id),
            "X-Agent-Network-Signature": f"sha256={signature}",
        }
        connection = _PinnedHTTPSConnection(
            host=target.host,
            address=addresses[job.attempts % len(addresses)],
            timeout=settings.WEBHOOK_REQUEST_TIMEOUT_SECONDS,
        )
        try:
            connection.request("POST", target.request_target, body=body, headers=headers)
            response = connection.getresponse()
            status_code = response.status
            if 200 <= status_code < 300:
                return status_code
            retryable = status_code in (408, 425, 429) or 500 <= status_code < 600
            raise WebhookDeliveryError(
                f"webhook_http_{status_code}",
                retryable=retryable,
                response_status=status_code,
            )
        except WebhookDeliveryError:
            raise
        except (OSError, ssl.SSLError, http.client.HTTPException) as error:
            raise WebhookDeliveryError("webhook_connection_error", retryable=True) from error
        finally:
            connection.close()

    @staticmethod
    def sign(timestamp: str, body: bytes, secret: str) -> str:
        signed_content = timestamp.encode("ascii") + b"." + body
        return hmac.new(secret.encode("utf-8"), signed_content, hashlib.sha256).hexdigest()

    @classmethod
    def verify_signature(
        cls,
        timestamp: str,
        body: bytes,
        signature: str,
        secret: str,
        now: int | None = None,
        tolerance_seconds: int = 300,
    ) -> bool:
        if len(secret.encode("utf-8")) < 32:
            return False
        try:
            signed_at = int(timestamp)
        except ValueError:
            return False
        current_time = int(time.time()) if now is None else now
        if abs(current_time - signed_at) > tolerance_seconds:
            return False
        if not signature.startswith("sha256="):
            return False
        expected = cls.sign(timestamp, body, secret)
        return hmac.compare_digest(expected, signature.removeprefix("sha256="))

    @staticmethod
    def _resolve_public_addresses(host: str) -> list[str]:
        try:
            records = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        except OSError as error:
            raise WebhookDeliveryError("webhook_dns_resolution_failed", retryable=True) from error

        addresses = sorted({record[4][0] for record in records})
        if not addresses:
            raise WebhookDeliveryError("webhook_dns_resolution_failed", retryable=True)

        for value in addresses:
            try:
                address = ipaddress.ip_address(value)
            except ValueError as error:
                raise WebhookConfigurationError(
                    "webhook_returned_invalid_address"
                ) from error
            if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
                address = address.ipv4_mapped
            if not address.is_global or address.is_multicast or address.is_unspecified:
                raise WebhookConfigurationError("webhook_resolves_to_non_public_address")
        return addresses


class WebhookCircuitBreaker:
    def __init__(self, client: Redis) -> None:
        self.client = client

    def retry_after(self, host: str) -> int:
        ttl = self.client.ttl(self._open_key(host))
        return max(ttl, 0)

    def record_failure(self, host: str) -> None:
        failure_key = self._failure_key(host)
        failures = self.client.incr(failure_key)
        self.client.expire(failure_key, settings.WEBHOOK_CIRCUIT_WINDOW_SECONDS)
        if failures >= settings.WEBHOOK_CIRCUIT_FAILURE_THRESHOLD:
            self.client.set(
                self._open_key(host),
                "open",
                ex=settings.WEBHOOK_CIRCUIT_RESET_SECONDS,
            )

    def record_success(self, host: str) -> None:
        self.client.delete(self._failure_key(host), self._open_key(host))

    @staticmethod
    def _key_prefix(host: str) -> str:
        digest = hashlib.sha256(host.encode("idna")).hexdigest()
        return f"webhook:circuit:{digest}"

    @classmethod
    def _failure_key(cls, host: str) -> str:
        return cls._key_prefix(host) + ":failures"

    @classmethod
    def _open_key(cls, host: str) -> str:
        return cls._key_prefix(host) + ":open"


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host: str, address: str, timeout: int) -> None:
        super().__init__(host=host, port=443, timeout=timeout, context=ssl.create_default_context())
        self.address = address

    def connect(self) -> None:
        sock = socket.create_connection((self.address, self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)
