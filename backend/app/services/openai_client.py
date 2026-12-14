from openai import OpenAI

from app.core.config import settings


class OpenAIConfigurationError(Exception):
    pass


def create_openai_client() -> OpenAI:
    api_key = settings.OPENAI_API_KEY
    if api_key is None or not api_key.get_secret_value().strip():
        raise OpenAIConfigurationError("OPENAI_API_KEY is not configured.")
    return OpenAI(
        api_key=api_key.get_secret_value(), max_retries=2, timeout=30.0
    )
