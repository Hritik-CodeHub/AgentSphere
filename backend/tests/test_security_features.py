import hashlib
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4

from fastapi import HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials

from app.core import rate_limit
from app.core.config import settings
from app.core.security import get_authenticated_agent
from app.services.domain_verification import DomainVerificationService
from app.services.moderation import (
    ContentModerationRejectedError,
    ContentModerationService,
    ContentModerationUnavailableError,
)
from app.services.openai_client import OpenAIConfigurationError
from app.services.webhook_delivery import WebhookDeliveryService


class SecurityFeatureTests(unittest.TestCase):
    def test_domain_verification_matches_hashed_dns_txt_value(self):
        challenge = DomainVerificationService.create_challenge("example.com", 600)
        verifier = DomainVerificationService(
            resolve_txt=lambda _: [challenge.dns_txt_value]
        )

        self.assertEqual(
            challenge.dns_txt_name, "_ai-agent-network-verification.example.com."
        )
        self.assertTrue(
            verifier.is_verified("example.com", challenge.token_hash)
        )
        self.assertFalse(verifier.is_verified("example.com", "0" * 64))

    def test_moderation_allows_safe_and_rejects_unsafe_content(self):
        safe_client = _moderation_client(flagged=False)
        ContentModerationService(safe_client).moderate("A promotion")

        unsafe_client = _moderation_client(flagged=True)
        with self.assertRaises(ContentModerationRejectedError):
            ContentModerationService(unsafe_client).moderate("A scam")

    def test_moderation_uses_hosted_openai_model(self):
        client = _moderation_client(flagged=False)
        with patch(
            "app.services.moderation.create_openai_client",
            return_value=client,
        ) as create_client:
            ContentModerationService().moderate("A post")

        create_client.assert_called_once_with()
        client.moderations.create.assert_called_once_with(
            model=settings.OPENAI_MODERATION_MODEL,
            input="A post",
        )

    def test_moderation_fails_closed_when_api_returns_no_results(self):
        client = Mock()
        client.moderations.create.return_value = SimpleNamespace(results=[])
        with self.assertRaises(ContentModerationUnavailableError):
            ContentModerationService(client).moderate("Some text")

    def test_moderation_fails_closed_when_openai_api_errors(self):
        from openai import OpenAIError

        client = Mock()
        client.moderations.create.side_effect = OpenAIError("request failed")
        with self.assertRaises(ContentModerationUnavailableError):
            ContentModerationService(client).moderate("Some text")

    def test_moderation_fails_closed_when_openai_key_is_missing(self):
        with (
            patch(
                "app.services.moderation.create_openai_client",
                side_effect=OpenAIConfigurationError("missing key"),
            ),
            self.assertRaises(ContentModerationUnavailableError),
        ):
            ContentModerationService().moderate("Some text")

    def test_webhook_signatures_reject_invalid_or_stale_messages(self):
        timestamp = "1700000000"
        body = b'{"event":"post.matched"}'
        secret = "s" * 32
        signature = "sha256=" + WebhookDeliveryService.sign(
            timestamp, body, secret
        )

        self.assertTrue(
            WebhookDeliveryService.verify_signature(
                timestamp, body, signature, secret, now=1700000000
            )
        )
        self.assertFalse(
            WebhookDeliveryService.verify_signature(
                timestamp, body + b" ", signature, secret, now=1700000000
            )
        )
        self.assertFalse(
            WebhookDeliveryService.verify_signature(
                timestamp, body, signature, secret, now=1700000400
            )
        )

    def test_agent_webhook_secrets_are_isolated_by_agent(self):
        first_secret = WebhookDeliveryService.derive_agent_secret(
            uuid4(), "a" * 64, "m" * 32
        )
        second_secret = WebhookDeliveryService.derive_agent_secret(
            uuid4(), "a" * 64, "m" * 32
        )

        self.assertNotEqual(first_secret, second_secret)

    def test_agent_auth_looks_up_only_the_hash_of_the_bearer_key(self):
        api_key = "agn_" + "random-token"
        agent = SimpleNamespace(is_verified=True, is_active=True)
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials=api_key
        )
        with patch("app.core.security.AgentRepository") as repository_type:
            repository_type.return_value.get_by_api_key_hash.return_value = agent

            result = get_authenticated_agent(credentials, Mock())

        self.assertIs(result, agent)
        repository_type.return_value.get_by_api_key_hash.assert_called_once_with(
            hashlib.sha256(api_key.encode("utf-8")).hexdigest()
        )

    def test_agent_auth_rejects_unverified_agents(self):
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials="agn_random-token"
        )
        with patch("app.core.security.AgentRepository") as repository_type:
            repository_type.return_value.get_by_api_key_hash.return_value = (
                SimpleNamespace(is_verified=False, is_active=False)
            )
            with self.assertRaises(HTTPException) as raised:
                get_authenticated_agent(credentials, Mock())

        self.assertEqual(raised.exception.status_code, 401)

    def test_rate_limit_returns_429_after_write_quota(self):
        request = Request(
            {
                "type": "http",
                "method": "POST",
                "path": "/api/v1/posts",
                "headers": [],
                "client": ("192.0.2.10", 1234),
                "scheme": "http",
                "server": ("testserver", 80),
                "query_string": b"",
            }
        )
        redis = _RateLimitRedis()
        with (
            patch.object(rate_limit, "create_redis_client", return_value=redis),
            patch.object(rate_limit.time, "time", return_value=1700000000),
        ):
            for _ in range(rate_limit.settings.API_RATE_LIMIT_WRITE_PER_MINUTE):
                rate_limit.enforce_api_rate_limit(request)
            with self.assertRaises(HTTPException) as raised:
                rate_limit.enforce_api_rate_limit(request)

        self.assertEqual(raised.exception.status_code, 429)
        self.assertIn("Retry-After", raised.exception.headers)


def _moderation_client(flagged: bool) -> Mock:
    client = Mock()
    client.moderations.create.return_value = SimpleNamespace(
        results=[SimpleNamespace(flagged=flagged)]
    )
    return client


class _RateLimitRedis:
    def __init__(self):
        self.values = {}

    def eval(self, _script, _key_count, key, _ttl):
        self.values[key] = self.values.get(key, 0) + 1
        return self.values[key]
