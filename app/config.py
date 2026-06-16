from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration, loaded from environment / .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ---- Core ----
    secret_key: str = "dev-insecure-secret-change-me"
    cors_origins: str = "http://localhost:5173"
    database_url: str = "sqlite:///./sitecreator.db"
    access_token_expire_minutes: int = 10080  # 7 days

    # ---- AI provider selection ----
    # One of: ollama | gemini | groq | claude
    llm_provider: str = "ollama"

    # Ollama (local, free, no API key). Run `ollama serve` + `ollama pull <model>`.
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"

    # Google Gemini (free tier; get a key at https://aistudio.google.com/apikey).
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    # Groq (free tier; get a key at https://console.groq.com/keys).
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    # Anthropic Claude (paid; https://console.anthropic.com/).
    anthropic_api_key: str = ""
    claude_model: str = "claude-opus-4-8"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
