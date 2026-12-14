"""Environment-based configuration via pydantic-settings."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


Environment = Literal["development", "staging", "production"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="RELEASEGUARD_",
        extra="ignore",
    )

    env: Environment = "development"
    log_level: str = "INFO"
    secret_key: SecretStr = Field(default=SecretStr("dev-only-insecure-key"))
    specs_dir: Path = Field(default=Path("specs/examples"))

    jira_base_url: str | None = Field(
        default=None,
        description="Jira Cloud site URL (e.g. https://your-domain.atlassian.net)",
    )
    jira_email: str | None = Field(
        default=None,
        description="Atlassian account email for API basic auth",
    )
    jira_api_token: SecretStr | None = Field(
        default=None,
        description="Jira API token (Atlassian account settings)",
    )
    jira_acceptance_criteria_field_id: str | None = Field(
        default=None,
        description="Optional Jira custom field id holding acceptance criteria",
    )

    llm_enabled: bool = Field(
        default=False,
        description="When true, use a real LLM adapter (not yet shipped); stub used by default",
    )
    llm_api_key: SecretStr | None = Field(
        default=None,
        description="Optional API key for RELEASEGUARD_LLM_* integrations",
    )
    llm_model: str | None = Field(
        default=None,
        description="Optional model id for LLM analyzer",
    )
    llm_base_url: str | None = Field(
        default=None,
        description="Optional LLM API base URL",
    )

    @property
    def jira_configured(self) -> bool:
        return bool(
            self.jira_base_url
            and self.jira_email
            and self.jira_api_token
            and self.jira_api_token.get_secret_value()
        )

    @property
    def environment(self) -> Environment:
        return self.env

    @field_validator("specs_dir", mode="before")
    @classmethod
    def coerce_specs_dir(cls, value: str | Path) -> Path:
        return Path(value)

    def require_production_secret(self) -> None:
        if self.env != "production":
            return
        key = self.secret_key.get_secret_value()
        if not key or key == "dev-only-insecure-key" or len(key) < 32:
            raise ValueError(
                "RELEASEGUARD_SECRET_KEY must be a strong secret (32+ chars) in production"
            )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.require_production_secret()
    return settings