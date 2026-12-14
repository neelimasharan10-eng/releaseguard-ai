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