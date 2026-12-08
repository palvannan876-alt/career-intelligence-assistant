"""Application settings and runtime provider configuration."""

from __future__ import annotations

from pathlib import Path
from threading import Lock
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ProviderMode = Literal["auto", "openai", "gemini", "ollama", "local_extractive"]


class Settings(BaseSettings):
    """Environment-backed configuration for the Career Intelligence Assistant."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_provider: str = "auto"

    openai_api_key: str = ""
    openai_chat_model: str = "gpt-4o-mini"
    openai_embed_model: str = "text-embedding-3-small"

    gemini_api_key: str = ""
    gemini_chat_model: str = "gemini-2.5-flash"
    gemini_embed_model: str = "text-embedding-004"

    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "llama3.2"
    ollama_embed_model: str = "nomic-embed-text"

    data_dir: str = "./data"
    top_k_per_pool: int = 5
    max_upload_mb: int = 10
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    @property
    def data_path(self) -> Path:
        path = Path(self.data_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def resolve_active_provider(self) -> str:
        """Select the effective provider when configured as 'auto'."""
        mode = (self.llm_provider or "auto").strip().lower()
        if mode != "auto":
            return mode
        if self.openai_api_key.strip():
            return "openai"
        if self.gemini_api_key.strip():
            return "gemini"
        return "local_extractive"


_settings_lock = Lock()
_settings = Settings()


def get_settings() -> Settings:
    """Return the active settings singleton."""
    with _settings_lock:
        return _settings


def update_runtime_settings(
    *,
    llm_provider: str | None = None,
    openai_api_key: str | None = None,
    gemini_api_key: str | None = None,
    ollama_base_url: str | None = None,
    chat_model: str | None = None,
) -> Settings:
    """Update provider settings in memory for the running session."""
    with _settings_lock:
        if llm_provider is not None:
            _settings.llm_provider = llm_provider.strip().lower()
        if openai_api_key is not None:
            _settings.openai_api_key = openai_api_key.strip()
        if gemini_api_key is not None:
            _settings.gemini_api_key = gemini_api_key.strip()
        if ollama_base_url is not None and ollama_base_url.strip():
            _settings.ollama_base_url = ollama_base_url.strip().rstrip("/")
        if chat_model is not None and chat_model.strip():
            active = _settings.resolve_active_provider()
            if active == "openai":
                _settings.openai_chat_model = chat_model.strip()
            elif active == "gemini":
                _settings.gemini_chat_model = chat_model.strip()
            elif active == "ollama":
                _settings.ollama_chat_model = chat_model.strip()
        return _settings
