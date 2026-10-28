import pytest
from pydantic import ValidationError

from app.config import Settings


def test_settings_defaults_match_runtime_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("PORT", "OFF_BASE_URL", "OFF_MAX_REQUESTS_PER_MINUTE", "LOG_LEVEL"):
        monkeypatch.delenv(name, raising=False)
    settings = Settings()
    assert settings.port == 8080
    assert settings.log_level == "INFO"
    assert settings.off_base_url == "https://world.openfoodfacts.org"
    assert settings.off_timeout_seconds == 3.0
    assert settings.off_max_requests_per_minute == 6
    assert settings.cache_max_entries == 1000
    assert settings.cache_ttl_seconds == 86400
    assert settings.cache_not_found_ttl_seconds == 3600


def test_settings_read_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "debug")
    monkeypatch.setenv("APP_ENV", " Production ")
    monkeypatch.setenv("OFF_BASIC_AUTH", "off:off")
    settings = Settings()
    assert settings.log_level == "DEBUG"
    assert settings.app_env == "production"
    assert settings.off_basic_auth.get_secret_value() == "off:off"
    assert "off:off" not in repr(settings)


def test_settings_reject_invalid_values() -> None:
    with pytest.raises(ValidationError):
        Settings(app_env="moon")
    with pytest.raises(ValidationError):
        Settings(off_timeout_seconds=0)


def test_off_auth_is_split_into_user_and_password() -> None:
    assert Settings(off_basic_auth="off:off").off_auth == ("off", "off")
    assert Settings(off_basic_auth="user:pa:ss").off_auth == ("user", "pa:ss")
    assert Settings(off_basic_auth="").off_auth is None


def test_off_basic_auth_without_colon_is_rejected() -> None:
    with pytest.raises(ValidationError, match="user:password"):
        Settings(off_basic_auth="justuser")
