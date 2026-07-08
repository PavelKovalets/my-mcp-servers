"""Server configuration sourced from the environment (never hardcoded)."""

import os

ENV_API_KEY = "GEOAPIFY_API_KEY"


class MissingApiKeyError(Exception):
    """Raised when the Geoapify API key is not configured."""


def get_api_key() -> str:
    """Return the Geoapify API key from the environment.

    Raises:
        MissingApiKeyError: if ``GEOAPIFY_API_KEY`` is unset or blank.
    """
    key = os.environ.get(ENV_API_KEY, "").strip()
    if not key:
        raise MissingApiKeyError(
            f"{ENV_API_KEY} is not set. Configure a Geoapify API key to render maps."
        )
    return key
