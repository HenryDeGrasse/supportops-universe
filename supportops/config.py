from pathlib import Path
import os

from dotenv import dotenv_values
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///supportops.db"
    api_base: str = "http://127.0.0.1:8000"
    web_base: str = "http://127.0.0.1:5173"
    model: str = "gpt-5-mini"
    runs_dir: Path = Path("runs")
    openai_api_key: str | None = None
    input_cost_per_million_tokens: float | None = 0.25
    output_cost_per_million_tokens: float | None = 2.00

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="SUPPORTOPS_",
        env_ignore_empty=True,
        extra="ignore",
    )


settings = Settings()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
MODEL_KEY_HINT = "OPENAI_API_KEY, SUPPORTOPS_OPENAI_API_KEY, or OPENROUTER_API_KEY"


def get_openai_api_key() -> str | None:
    env_file = dotenv_values(".env")
    key = (
        os.getenv("OPENAI_API_KEY")
        or os.getenv("SUPPORTOPS_OPENAI_API_KEY")
        or env_file.get("OPENAI_API_KEY")
        or env_file.get("SUPPORTOPS_OPENAI_API_KEY")
        or settings.openai_api_key
    )
    return normalize_api_key(key)


def get_openrouter_api_key() -> str | None:
    env_file = dotenv_values(".env")
    key = os.getenv("OPENROUTER_API_KEY") or env_file.get("OPENROUTER_API_KEY")
    return normalize_api_key(key)


def get_model_provider() -> str | None:
    if get_openai_api_key() is not None:
        return "openai"
    if get_openrouter_api_key() is not None:
        return "openrouter"
    return None


def get_model_api_key() -> str | None:
    return get_openai_api_key() or get_openrouter_api_key()


def normalize_api_key(key: str | None) -> str | None:
    if key is None:
        return None
    stripped = key.strip()
    if not stripped or stripped in PLACEHOLDER_API_KEYS:
        return None
    if stripped.startswith("<") and stripped.endswith(">"):
        return None
    return stripped


def has_openai_api_key() -> bool:
    return get_model_api_key() is not None


PLACEHOLDER_API_KEYS = {
    "...",
    "changeme",
    "change-me",
    "replace-me",
    "replace_me",
    "your-key",
    "your_api_key",
    "your_api_key_here",
    "OPENAI_API_KEY",
    "SUPPORTOPS_OPENAI_API_KEY",
    "OPENROUTER_API_KEY",
}
