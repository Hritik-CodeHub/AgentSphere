from openai import OpenAI, OpenAIError

from app.services.openai_client import OpenAIConfigurationError, create_openai_client

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSIONS = 1536


class EmbeddingServiceError(Exception):
    pass


class EmbeddingService:
    def __init__(self, client: OpenAI | None = None) -> None:
        self._client = client

    def embed_text(self, text: str) -> list[float]:
        client = self._get_client()
        try:
            response = client.embeddings.create(model=EMBEDDING_MODEL, input=text)
        except OpenAIError as error:
            raise EmbeddingServiceError("OpenAI embedding request failed.") from error

        if not response.data or len(response.data[0].embedding) != EMBEDDING_DIMENSIONS:
            raise EmbeddingServiceError("OpenAI returned an embedding with an unexpected dimension.")
        return response.data[0].embedding

    def _get_client(self) -> OpenAI:
        if self._client is None:
            try:
                self._client = create_openai_client()
            except OpenAIConfigurationError as error:
                raise EmbeddingServiceError(str(error)) from error
        return self._client
