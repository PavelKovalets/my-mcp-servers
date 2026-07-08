"""Pure geometry: convert a center point + km extent into a geographic bounding box."""

import math
from dataclasses import dataclass

# Spherical approximation (see specs/001-osm-static-map/research.md §2).
_KM_PER_DEG_LAT = 110.574
_KM_PER_DEG_LON_EQUATOR = 111.320
# Floor for cos(lat) so a center exactly at a pole does not divide by zero.
_MIN_COS_LAT = 1e-6


@dataclass(frozen=True)
class BoundingBox:
    min_lon: float
    min_lat: float
    max_lon: float
    max_lat: float

    def to_rect(self) -> str:
        """Serialize as Geoapify's ``rect:min_lon,min_lat,max_lon,max_lat``."""
        return f"rect:{self.min_lon},{self.min_lat},{self.max_lon},{self.max_lat}"


def to_bounding_box(
    center_lat: float, center_lon: float, width_km: float, height_km: float
) -> BoundingBox:
    """Return the bounding box covering ``width_km`` x ``height_km`` around the center.

    This is a pure spherical approximation; range validity (poles/antimeridian/oversized
    extents) is enforced separately by ``models.validate_bounding_box``.
    """
    delta_lat = (height_km / 2) / _KM_PER_DEG_LAT
    cos_lat = max(math.cos(math.radians(center_lat)), _MIN_COS_LAT)
    delta_lon = (width_km / 2) / (_KM_PER_DEG_LON_EQUATOR * cos_lat)
    return BoundingBox(
        min_lon=center_lon - delta_lon,
        min_lat=center_lat - delta_lat,
        max_lon=center_lon + delta_lon,
        max_lat=center_lat + delta_lat,
    )
