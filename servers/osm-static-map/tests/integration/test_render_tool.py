import base64

import httpx
import pytest
import respx
from mcp.server.fastmcp import Image
from mcp.server.fastmcp.exceptions import ToolError

from osm_static_map.config import ENV_API_KEY
from osm_static_map.geoapify import STATICMAP_URL
from osm_static_map.server import render_static_map

PNG = b"\x89PNG\r\n\x1a\n-mock-image-bytes"


@pytest.fixture(autouse=True)
def _default_key(monkeypatch):
    monkeypatch.setenv(ENV_API_KEY, "test-key")


@respx.mock
def test_render_returns_inline_image():
    route = respx.get(STATICMAP_URL).mock(return_value=httpx.Response(200, content=PNG))
    result = render_static_map(center_lat=48.8584, center_lon=2.2945, width_km=2, height_km=1.5)
    assert isinstance(result, Image)
    content = result.to_image_content()
    assert content.mimeType == "image/png"
    assert base64.b64decode(content.data) == PNG
    assert route.called
    assert route.calls.last.request.url.params["apiKey"] == "test-key"


@respx.mock
def test_overrides_change_request_and_format():
    route = respx.get(STATICMAP_URL).mock(return_value=httpx.Response(200, content=PNG))
    result = render_static_map(
        center_lat=48.0,
        center_lon=2.0,
        width_km=2,
        height_km=1.5,
        style="dark-matter",
        format="jpeg",
        width_px=1600,
        height_px=1200,
    )
    params = route.calls.last.request.url.params
    assert params["style"] == "dark-matter"
    assert params["format"] == "jpeg"
    assert params["width"] == "1600"
    assert result.to_image_content().mimeType == "image/jpeg"


@respx.mock
def test_invalid_input_makes_no_http_call():
    route = respx.get(STATICMAP_URL).mock(return_value=httpx.Response(200, content=PNG))
    with pytest.raises(ToolError):
        render_static_map(center_lat=120.0, center_lon=2.0, width_km=2, height_km=1.5)
    assert not route.called


@respx.mock
def test_oversized_extent_rejected_without_http():
    route = respx.get(STATICMAP_URL).mock(return_value=httpx.Response(200, content=PNG))
    with pytest.raises(ToolError):
        render_static_map(center_lat=0.0, center_lon=0.0, width_km=50000, height_km=50000)
    assert not route.called


def test_missing_key_reports_configuration(monkeypatch):
    monkeypatch.delenv(ENV_API_KEY, raising=False)
    with pytest.raises(ToolError) as exc:
        render_static_map(center_lat=48.0, center_lon=2.0, width_km=2, height_km=1.5)
    assert ENV_API_KEY in str(exc.value)


@respx.mock
def test_credential_rejected(monkeypatch):
    monkeypatch.setenv(ENV_API_KEY, "bad-key")
    respx.get(STATICMAP_URL).mock(return_value=httpx.Response(401))
    with pytest.raises(ToolError) as exc:
        render_static_map(center_lat=48.0, center_lon=2.0, width_km=2, height_km=1.5)
    assert "key" in str(exc.value).lower()


@respx.mock
def test_upstream_server_error():
    respx.get(STATICMAP_URL).mock(return_value=httpx.Response(500))
    with pytest.raises(ToolError):
        render_static_map(center_lat=48.0, center_lon=2.0, width_km=2, height_km=1.5)


@respx.mock
def test_upstream_timeout():
    respx.get(STATICMAP_URL).mock(side_effect=httpx.TimeoutException("boom"))
    with pytest.raises(ToolError):
        render_static_map(center_lat=48.0, center_lon=2.0, width_km=2, height_km=1.5)
