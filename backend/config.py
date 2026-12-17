"""Settings and API key check."""
import os
from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = os.getenv("MODEL_NAME", "google_genai:gemini-3-flash-preview")

# provider prefix -> environment variable that must be set
KEY_NAMES = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "google_genai": "GOOGLE_API_KEY",
}


def required_key_name(model_name: str = MODEL_NAME) -> str | None:
    provider = model_name.split(":", 1)[0]
    return KEY_NAMES.get(provider)


def check_api_key(model_name: str = MODEL_NAME) -> None:
    """Raise a clear error if the needed API key is missing."""
    key_name = required_key_name(model_name)
    if key_name and not os.getenv(key_name):
        raise RuntimeError(
            f"{key_name} is not set. Copy .env.example to .env and add your key."
        )
