from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    DATABASE_URL: SecretStr
    OPENAI_API_KEY: SecretStr | None = None
    OPENAI_RERANKING_MODEL: str = "gpt-4o-mini"
    OPENAI_MODERATION_MODEL: str = "omni-moderation-latest"
    REDIS_URL: SecretStr = SecretStr("redis://localhost:6379/0")
    REDIS_POSTS_STREAM: str = "post.published"
    REDIS_POSTS_CONSUMER_GROUP: str = "post-routing-workers"
    REDIS_POSTS_DEAD_STREAM: str = "post.published.failed"
    POST_EVENT_MAX_ATTEMPTS: int = 3
    REDIS_PENDING_IDLE_MS: int = 30000
    WEBHOOK_SIGNING_SECRET: SecretStr | None = None
    WEBHOOK_MAX_ATTEMPTS: int = 5
    WEBHOOK_RETRY_BASE_SECONDS: int = 2
    WEBHOOK_RETRY_MAX_SECONDS: int = 300
    WEBHOOK_CIRCUIT_FAILURE_THRESHOLD: int = 5
    WEBHOOK_CIRCUIT_WINDOW_SECONDS: int = 60
    WEBHOOK_CIRCUIT_RESET_SECONDS: int = 60
    WEBHOOK_WORKER_POLL_SECONDS: int = 1
    WEBHOOK_WORKER_BATCH_SIZE: int = 10
    WEBHOOK_JOB_STALE_SECONDS: int = 300
    WEBHOOK_REQUEST_TIMEOUT_SECONDS: int = 10
    AGENT_VERIFICATION_TTL_SECONDS: int = 604800
    API_RATE_LIMIT_READ_PER_MINUTE: int = 120
    API_RATE_LIMIT_WRITE_PER_MINUTE: int = 30
    API_RATE_LIMIT_REGISTRATION_PER_MINUTE: int = 5
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()