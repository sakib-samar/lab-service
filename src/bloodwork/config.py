from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str = ""
    service_auth_token: str = "dev-token-change-me"
    extraction_model: str = "claude-sonnet-4-6"
    narrative_model: str = "claude-haiku-4-5-20251001"
    max_upload_mb: int = 15
    llm_timeout_seconds: int = 60


settings = Settings()
