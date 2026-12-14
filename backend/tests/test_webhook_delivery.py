import hashlib
import hmac
import json
import socket
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from app.core.config import settings
from app.schemas.agent import AgentRegistration
from app.schemas.notification import ClaimedNotification
from app.services.webhook_delivery import (
    WebhookCircuitBreaker,
    WebhookConfigurationError,
    WebhookDeliveryError,
    WebhookDeliveryService,
    WebhookTarget,
)
from app.workers.notification_consumer import NotificationDeliveryWorker


class WebhookDeliveryTests(unittest.TestCase):
    def setUp(self):
        self.service = WebhookDeliveryService(signing_secret="s" * 32)

    def test_target_requires_https_and_registered_company_domain(self):
        target = self.service.validate_target(
            "https://hooks.example.com/events", "example.com"
        )
        self.assertEqual(target, WebhookTarget("hooks.example.com", "/events"))

        with self.assertRaises(WebhookConfigurationError):
            self.service.validate_target("http://hooks.example.com/events", "example.com")
        with self.assertRaises(WebhookConfigurationError):
            self.service.validate_target("https://example.net/events", "example.com")
        with self.assertRaises(WebhookConfigurationError):
            self.service.validate_target("https://127.0.0.1/events", "example.com")

    def test_agent_registration_rejects_unsafe_webhook_urls(self):
        registration = {
            "company_name": "Example",
            "industry_category": "technology",
            "company_domain": "example.com",
            "webhook_url": "https://hooks.example.com/events",
            "interest_manifesto": "Relevant updates",
        }
        self.assertEqual(
            AgentRegistration.model_validate(registration).webhook_url.host,
            "hooks.example.com",
        )

        for unsafe_url in (
            "http://hooks.example.com/events",
            "https://hooks.example.com:8443/events",
            "https://hooks.example.net/events",
            "https://127.0.0.1/events",
        ):
            with self.subTest(url=unsafe_url):
                with self.assertRaises(ValueError):
                    AgentRegistration.model_validate(
                        {**registration, "webhook_url": unsafe_url}
                    )

    def test_signing_uses_timestamp_and_exact_body(self):
        body = b'{"event":"post.matched"}'
        timestamp = "1700000000"
        expected = hmac.new(
            b"s" * 32, timestamp.encode("ascii") + b"." + body, hashlib.sha256
        ).hexdigest()

        self.assertEqual(self.service.sign(timestamp, body, "s" * 32), expected)

    def test_delivery_posts_signed_payload_and_accepts_2xx(self):
        job = self._job()
        connection = Mock()
        connection.getresponse.return_value.status = 204
        target = WebhookTarget("hooks.example.com", "/events?source=network")

        with (
            patch.object(
                self.service,
                "_resolve_public_addresses",
                return_value=["8.8.8.8"],
            ),
            patch("app.services.webhook_delivery._PinnedHTTPSConnection", return_value=connection),
            patch("app.services.webhook_delivery.time.time", return_value=1700000000),
        ):
            status = self.service.deliver(job, target)

        self.assertEqual(status, 204)
        args, kwargs = connection.request.call_args
        self.assertEqual(args[:2], ("POST", "/events?source=network"))
        payload = json.loads(kwargs["body"])
        self.assertEqual(payload["event"], "post.matched")
        self.assertEqual(payload["notification_id"], str(job.id))
        agent_secret = self.service.derive_agent_secret(
            job.target_agent_id, job.target_api_key_hash, "s" * 32
        )
        signed = self.service.sign("1700000000", kwargs["body"], agent_secret)
        self.assertEqual(kwargs["headers"]["X-Agent-Network-Signature"], f"sha256={signed}")
        connection.close.assert_called_once()

    def test_retryable_http_status_is_reported(self):
        job = self._job()
        connection = Mock()
        connection.getresponse.return_value.status = 503

        with (
            patch.object(
                self.service,
                "_resolve_public_addresses",
                return_value=["8.8.8.8"],
            ),
            patch("app.services.webhook_delivery._PinnedHTTPSConnection", return_value=connection),
            self.assertRaises(WebhookDeliveryError) as raised,
        ):
            self.service.deliver(job, WebhookTarget("hooks.example.com", "/"))

        self.assertTrue(raised.exception.retryable)
        self.assertEqual(raised.exception.response_status, 503)

    def test_rejects_dns_answers_containing_private_addresses(self):
        private_record = (
            socket.AF_INET,
            socket.SOCK_STREAM,
            socket.IPPROTO_TCP,
            "",
            ("127.0.0.1", 443),
        )
        with patch(
            "app.services.webhook_delivery.socket.getaddrinfo",
            return_value=[private_record],
        ):
            with self.assertRaises(WebhookConfigurationError):
                self.service._resolve_public_addresses("hooks.example.com")

    def test_circuit_opens_after_configured_failure_threshold(self):
        redis = _MemoryRedis()
        circuit = WebhookCircuitBreaker(redis)

        for _ in range(settings.WEBHOOK_CIRCUIT_FAILURE_THRESHOLD):
            circuit.record_failure("hooks.example.com")

        self.assertGreater(circuit.retry_after("hooks.example.com"), 0)
        circuit.record_success("hooks.example.com")
        self.assertEqual(circuit.retry_after("hooks.example.com"), 0)

    def test_retryable_failure_uses_exponential_backoff(self):
        worker = NotificationDeliveryWorker.__new__(NotificationDeliveryWorker)
        worker.circuit_breaker = Mock()
        job = self._job()

        with patch.object(worker, "_defer") as defer:
            worker._handle_delivery_error(
                job,
                "hooks.example.com",
                attempts=2,
                error=WebhookDeliveryError("webhook_connection_error", retryable=True),
            )

        worker.circuit_breaker.record_failure.assert_called_once_with("hooks.example.com")
        defer.assert_called_once_with(
            job, settings.WEBHOOK_RETRY_BASE_SECONDS * 2, "webhook_connection_error"
        )

    @staticmethod
    def _job():
        return ClaimedNotification(
            id=uuid4(),
            post_id=uuid4(),
            target_agent_id=uuid4(),
            target_api_key_hash="a" * 64,
            author_agent_id=uuid4(),
            webhook_url="https://hooks.example.com/events",
            company_domain="example.com",
            company_name="Example",
            interest_manifesto="Relevant updates",
            title="A post",
            content="Post body",
            is_active=True,
            attempts=0,
            agent_response_status="PENDING",
        )


class _MemoryRedis:
    def __init__(self):
        self.values = {}
        self.expirations = {}

    def incr(self, key):
        self.values[key] = int(self.values.get(key, 0)) + 1
        return self.values[key]

    def expire(self, key, seconds):
        self.expirations[key] = seconds
        return True

    def set(self, key, value, ex):
        self.values[key] = value
        self.expirations[key] = ex

    def ttl(self, key):
        return self.expirations.get(key, -2)

    def delete(self, *keys):
        for key in keys:
            self.values.pop(key, None)
            self.expirations.pop(key, None)
