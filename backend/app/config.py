import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"


def get_geoapify_api_key() -> str | None:
    """Load the project-root .env and return a configured key without exposing it."""
    load_dotenv(dotenv_path=ENV_FILE, override=False)
    value = os.getenv("GEOAPIFY_API_KEY", "").strip()
    return value or None


def geoapify_key_status() -> str:
    return "key is configured" if get_geoapify_api_key() else "key is not configured"


def get_openai_api_key() -> str | None:
    load_dotenv(dotenv_path=ENV_FILE, override=False)
    value = os.getenv("OPENAI_API_KEY", "").strip()
    return value or None


def get_openai_model() -> str:
    load_dotenv(dotenv_path=ENV_FILE, override=False)
    return os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
