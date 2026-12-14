import pytest

from releaseguard.infrastructure.config import Settings, get_settings


def test_settings_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    get_settings.cache_clear()
    monkeypatch.delenv("RELEASEGUARD_ENV", raising=False)
    monkeypatch.setenv("RELEASEGUARD_LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("RELEASEGUARD_ENV", "staging")
    settings = Settings()
    assert settings.log_level == "DEBUG"
    assert settings.environment == "staging"


def test_production_requires_strong_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RELEASEGUARD_ENV", raising=False)
    monkeypatch.setenv("RELEASEGUARD_ENV", "production")
    monkeypatch.setenv("RELEASEGUARD_SECRET_KEY", "short")
    settings = Settings()
    with pytest.raises(ValueError, match="SECRET_KEY"):
        settings.require_production_secret()