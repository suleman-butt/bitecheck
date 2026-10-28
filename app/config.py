"""Runtime configuration from environment variables (SPEC-01 §10.2)."""

from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]
AppEnv = Literal["local", "staging", "production"]


class Settings(BaseSettings):
    """All settings come from environment variables; names match §10.2 (case-insensitive)."""

    model_config = SettingsConfigDict(case_sensitive=False, extra="ignore")

    port: int = Field(default=8080, ge=1, le=65535)
    app_env: AppEnv = "local"
    log_level: LogLevel = "INFO"

    app_version: str = "0.0.0-dev"
    git_commit_sha: str = "unknown"
    build_time: str = "unknown"

    off_base_url: str = "https://world.openfoodfacts.org"
    off_basic_auth: SecretStr = SecretStr("")
    off_contact_email: str = "contact@example.com"
    off_timeout_seconds: float = Field(default=3.0, gt=0)
    off_max_requests_per_minute: int = Field(default=6, ge=1)

    cache_max_entries: int = Field(default=1000, ge=1)
    cache_ttl_seconds: int = Field(default=86400, ge=1)
    cache_not_found_ttl_seconds: int = Field(default=3600, ge=1)

    @field_validator("log_level", mode="before")
    @classmethod
    def _upper_log_level(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @field_validator("off_basic_auth")
    @classmethod
    def _basic_auth_format(cls, value: SecretStr) -> SecretStr:
        secret = value.get_secret_value()
        if secret and ":" not in secret:
            raise ValueError("OFF_BASIC_AUTH must have the format user:password")
        return value

    @property
    def off_auth(self) -> tuple[str, str] | None:
        """(user, password) for httpx, or None when OFF_BASIC_AUTH is empty."""
        secret = self.off_basic_auth.get_secret_value()
        if not secret:
            return None
        user, password = secret.split(":", 1)
        return user, password

    @field_validator("app_env", mode="before")
    @classmethod
    def _lower_app_env(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value
