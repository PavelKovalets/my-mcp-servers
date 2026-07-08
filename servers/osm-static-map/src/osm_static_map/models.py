"""Tool parameters, defaults, allowed values, and input validation."""

from dataclasses import dataclass

from osm_static_map.geometry import BoundingBox

DEFAULT_WIDTH_PX = 800
DEFAULT_HEIGHT_PX = 600
DEFAULT_STYLE = "osm-bright"
DEFAULT_FORMAT = "png"
DEFAULT_SCALE = 1
MAX_PX = 2000

# OpenStreetMap-based Geoapify styles (initial supported set).
ALLOWED_STYLES = frozenset(
    {
        "osm-carto",
        "osm-bright",
        "osm-bright-grey",
        "osm-bright-smooth",
        "klokantech-basic",
        "positron",
        "dark-matter",
        "toner",
        "toner-grey",
    }
)
ALLOWED_FORMATS = frozenset({"png", "jpeg"})
ALLOWED_SCALES = frozenset({1, 2})


class ValidationError(Exception):
    """Raised when tool input (or its derived bounding box) is invalid."""


@dataclass(frozen=True)
class MapRenderRequest:
    center_lat: float
    center_lon: float
    width_km: float
    height_km: float
    width_px: int = DEFAULT_WIDTH_PX
    height_px: int = DEFAULT_HEIGHT_PX
    style: str = DEFAULT_STYLE
    format: str = DEFAULT_FORMAT
    scale: int = DEFAULT_SCALE


def validate_request(req: MapRenderRequest) -> None:
    """Validate the raw inputs. Raises ValidationError naming the first bad field."""
    if not -90 <= req.center_lat <= 90:
        raise ValidationError(f"center_lat must be between -90 and 90, got {req.center_lat}")
    if not -180 <= req.center_lon <= 180:
        raise ValidationError(f"center_lon must be between -180 and 180, got {req.center_lon}")
    if req.width_km <= 0:
        raise ValidationError(f"width_km must be greater than 0, got {req.width_km}")
    if req.height_km <= 0:
        raise ValidationError(f"height_km must be greater than 0, got {req.height_km}")
    if not 1 <= req.width_px <= MAX_PX:
        raise ValidationError(f"width_px must be between 1 and {MAX_PX}, got {req.width_px}")
    if not 1 <= req.height_px <= MAX_PX:
        raise ValidationError(f"height_px must be between 1 and {MAX_PX}, got {req.height_px}")
    if req.style not in ALLOWED_STYLES:
        raise ValidationError(f"style must be one of {sorted(ALLOWED_STYLES)}, got {req.style!r}")
    if req.format not in ALLOWED_FORMATS:
        raise ValidationError(
            f"format must be one of {sorted(ALLOWED_FORMATS)}, got {req.format!r}"
        )
    if req.scale not in ALLOWED_SCALES:
        raise ValidationError(f"scale must be one of {sorted(ALLOWED_SCALES)}, got {req.scale}")


def validate_bounding_box(bbox: BoundingBox) -> None:
    """Reject boxes outside valid coordinate ranges (too large, or crossing pole/antimeridian)."""
    if bbox.min_lat < -90 or bbox.max_lat > 90:
        raise ValidationError(
            "area too large to render: the requested height reaches beyond the poles"
        )
    if bbox.min_lon < -180 or bbox.max_lon > 180:
        raise ValidationError(
            "area too large to render, or it crosses the antimeridian "
            "(longitude leaves the -180..180 range); antimeridian wrapping is not supported"
        )
