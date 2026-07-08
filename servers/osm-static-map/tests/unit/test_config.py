import pytest

from osm_static_map.config import ENV_API_KEY, MissingApiKeyError, get_api_key


def test_returns_env_value(monkeypatch):
    monkeypatch.setenv(ENV_API_KEY, "abc123")
    assert get_api_key() == "abc123"


def test_strips_surrounding_whitespace(monkeypatch):
    monkeypatch.setenv(ENV_API_KEY, "  spaced  ")
    assert get_api_key() == "spaced"


def test_missing_raises(monkeypatch):
    monkeypatch.delenv(ENV_API_KEY, raising=False)
    with pytest.raises(MissingApiKeyError):
        get_api_key()


def test_empty_raises(monkeypatch):
    monkeypatch.setenv(ENV_API_KEY, "   ")
    with pytest.raises(MissingApiKeyError):
        get_api_key()
