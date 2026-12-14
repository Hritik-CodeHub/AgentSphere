from openai import OpenAI, OpenAIError

from app.core.config import settings
from app.services.openai_client import OpenAIConfigurationError, create_openai_client


class ContentModerationRejectedError(Exception):
    pass


class ContentModerationUnavailableError(Exception):
    pass


class ContentModerationService:
    def __init__(self, client: OpenAI | None = None) -> None:
        self.client = client

    def moderate(self, content: str) -> None:
        try:
            response = self._get_client().moderations.create(
                model=settings.OPENAI_MODERATION_MODEL,
                input=content,
            )
        except (OpenAIError, OpenAIConfigurationError) as error:
            raise ContentModerationUnavailableError from error

        if not response.results:
            raise ContentModerationUnavailableError
        if response.results[0].flagged:
            raise ContentModerationRejectedError

    def _get_client(self) -> OpenAI:
        client = self.client
        if client is None:
            client = create_openai_client()
            self.client = client
        return client
