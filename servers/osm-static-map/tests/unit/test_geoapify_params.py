from osm_static_map.geoapify import build_params
from osm_static_map.geometry import to_bounding_box
from osm_static_map.models import DEFAULT_FORMAT, DEFAULT_STYLE, MapRenderRequest


def make(**overrides) -> MapRenderRequest:
    base = dict(center_lat=48.0, center_lon=2.0, width_km=2.0, height_km=1.5)
    base.update(overrides)
    return MapRenderRequest(**base)


def params_for(req: MapRenderRequest) -> dict[str, str]:
    bbox = to_bounding_box(req.center_lat, req.center_lon, req.width_km, req.height_km)
    return build_params(req, bbox)


def test_defaults_present_in_params():
    p = params_for(make())
    assert p["style"] == DEFAULT_STYLE
    assert p["format"] == DEFAULT_FORMAT
    assert p["width"] == "800"
    assert p["height"] == "600"
    assert p["scaleFactor"] == "1"
    assert p["area"].startswith("rect:")


def test_area_matches_bounding_box():
    req = make()
    bbox = to_bounding_box(req.center_lat, req.center_lon, req.width_km, req.height_km)
    assert build_params(req, bbox)["area"] == bbox.to_rect()


def test_overrides_flow_into_params():
    p = params_for(make(style="dark-matter", format="jpeg", width_px=1600, height_px=1200, scale=2))
    assert p["style"] == "dark-matter"
    assert p["format"] == "jpeg"
    assert p["width"] == "1600"
    assert p["height"] == "1200"
    assert p["scaleFactor"] == "2"


def test_api_key_not_in_params():
    assert "apiKey" not in params_for(make())
