import pytest

from osm_static_map.geometry import to_bounding_box
from osm_static_map.models import (
    MAX_PX,
    MapRenderRequest,
    ValidationError,
    validate_bounding_box,
    validate_request,
)


def make(**overrides) -> MapRenderRequest:
    base = dict(center_lat=48.0, center_lon=2.0, width_km=2.0, height_km=1.5)
    base.update(overrides)
    return MapRenderRequest(**base)


def test_valid_request_passes():
    validate_request(make())


@pytest.mark.parametrize(
    "field,value",
    [
        ("center_lat", 120.0),
        ("center_lat", -91.0),
        ("center_lon", 181.0),
        ("center_lon", -181.0),
        ("width_km", 0.0),
        ("width_km", -1.0),
        ("height_km", 0.0),
        ("width_px", 0),
        ("width_px", MAX_PX + 1),
        ("height_px", MAX_PX + 1),
    ],
)
def test_invalid_field_rejected_names_field(field, value):
    with pytest.raises(ValidationError) as exc:
        validate_request(make(**{field: value}))
    assert field in str(exc.value)


def test_px_over_ceiling_names_the_maximum():
    with pytest.raises(ValidationError) as exc:
        validate_request(make(width_px=5000))
    assert str(MAX_PX) in str(exc.value)


@pytest.mark.parametrize(
    "field,value",
    [("style", "no-such-style"), ("format", "gif"), ("scale", 3)],
)
def test_invalid_enum_rejected(field, value):
    with pytest.raises(ValidationError):
        validate_request(make(**{field: value}))


def test_bbox_in_range_passes():
    validate_bounding_box(to_bounding_box(48.0, 2.0, 2.0, 1.5))


def test_bbox_oversized_extent_rejected():
    with pytest.raises(ValidationError):
        validate_bounding_box(to_bounding_box(0.0, 0.0, 50000.0, 50000.0))


def test_bbox_antimeridian_rejected():
    with pytest.raises(ValidationError):
        validate_bounding_box(to_bounding_box(0.0, 179.9, 100.0, 10.0))
