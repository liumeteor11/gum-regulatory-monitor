"""Environment-backed settings for the prototype."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


@dataclass(frozen=True)
class Settings:
    """Runtime configuration; secrets stay in the environment."""

    app_env: str = "development"
    database_path: Path = Path("data/app.db")
    app_secret_key: str | None = None
    secret_key_path: Path = Path("data/.secret_key")
    attachments_dir: Path = Path("data/attachments")
    llm_api_key: str | None = None
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: int = 60
    collect_days: int = 90
    collect_limit: int = 8

    @property
    def llm_enabled(self) -> bool:
        return bool(self.llm_api_key and self.llm_api_key.strip())

    @classmethod
    def from_env(cls) -> Settings:
        load_dotenv(override=False)
        api_key = os.getenv("LLM_API_KEY")
        secret_key = os.getenv("APP_SECRET_KEY")
        return cls(
            app_env=os.getenv("APP_ENV", "development"),
            database_path=Path(os.getenv("DATABASE_PATH", "data/app.db")),
            app_secret_key=secret_key if secret_key and secret_key.strip() else None,
            secret_key_path=Path(os.getenv("SECRET_KEY_PATH", "data/.secret_key")),
            attachments_dir=Path(os.getenv("ATTACHMENTS_DIR", "data/attachments")),
            llm_api_key=api_key if api_key and api_key.strip() else None,
            llm_base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
            llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
            llm_timeout_seconds=_env_int("LLM_TIMEOUT_SECONDS", 60),
            collect_days=_env_int("COLLECT_DAYS", 90),
            collect_limit=_env_int("COLLECT_LIMIT", 8),
        )
