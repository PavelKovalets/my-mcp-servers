"""Geoapify Static Maps integration: build request params and fetch the image.

This module is the network seam — the only place that talks to the outside world — so tests can
mock it deterministically.
"""

import httpx

from osm_static_map.geometry import BoundingBox
from osm_static_map.models import MapRenderRequest

STATICMAP_URL = "https://maps.geoapify.com/v1/staticmap"
_TIMEOUT_SECONDS = 15.0


class UpstreamError(Exception):
    """Raised when the rendering service fails or rejects the request."""


def build_params(req: MapRenderRequest, bbox: BoundingBox) -> dict[str, str]:
    """Build the Geoapify query parameters (excluding the API key)."""
    return {
        "style": req.style,
        "width": str(req.width_px),
        "height": str(req.height_px),
        "area": bbox.to_rect(),
        "scaleFactor": str(req.scale),
        "format": req.format,
    }


def fetch_map(params: dict[str, str], api_key: str) -> tuple[bytes, str]:
    """Fetch the rendered image; return ``(image_bytes, format)``.

    Raises:
        UpstreamError: on timeout, transport error, or a non-success HTTP status.
    """
    query = {**params, "apiKey": api_key}
    try:
        response = httpx.get(STATICMAP_URL, params=query, timeout=_TIMEOUT_SECONDS)
    except httpx.TimeoutException as exc:
        raise UpstreamError("the map rendering service timed out") from exc
    except httpx.HTTPError as exc:
        raise UpstreamError(f"could not reach the map rendering service: {exc}") from exc

    if response.status_code in (401, 403):
        raise UpstreamError(
            "the map rendering service rejected the API key (check GEOAPIFY_API_KEY)"
        )
    if response.status_code >= 400:
        raise UpstreamError(f"the map rendering service returned HTTP {response.status_code}")
    return response.content, params["format"]
