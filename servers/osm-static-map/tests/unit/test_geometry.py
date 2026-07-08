import math

import pytest

from osm_static_map.geometry import BoundingBox, to_bounding_box


def test_bbox_centered_and_symmetric():
    bbox = to_bounding_box(0.0, 0.0, 2.0, 2.0)
    # at the equator cos(lat)=1; half-extent is 1 km each way
    assert bbox.max_lat == pytest.approx(1 / 110.574)
    assert bbox.max_lon == pytest.approx(1 / 111.320)
    assert bbox.min_lat == pytest.approx(-bbox.max_lat)
    assert bbox.min_lon == pytest.approx(-bbox.max_lon)


def test_latitude_scaling_widens_longitude_span():
    eq_span = _lon_span(to_bounding_box(0.0, 10.0, 10.0, 10.0))
    hi_span = _lon_span(to_bounding_box(60.0, 10.0, 10.0, 10.0))
    assert hi_span > eq_span
    assert hi_span == pytest.approx(eq_span / math.cos(math.radians(60)), rel=1e-6)


def test_cos_floor_guards_division_at_pole():
    # exactly at the pole cos(lat)=0 — must not raise ZeroDivisionError
    bbox = to_bounding_box(90.0, 0.0, 1.0, 1.0)
    assert isinstance(bbox, BoundingBox)


def test_to_rect_serialization():
    bbox = BoundingBox(min_lon=1.0, min_lat=2.0, max_lon=3.0, max_lat=4.0)
    assert bbox.to_rect() == "rect:1.0,2.0,3.0,4.0"


def _lon_span(bbox: BoundingBox) -> float:
    return bbox.max_lon - bbox.min_lon
