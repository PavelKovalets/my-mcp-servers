"""FastMCP server exposing the ``render_static_map`` tool."""

from mcp.server.fastmcp import FastMCP, Image
from mcp.server.fastmcp.exceptions import ToolError

from osm_static_map import config, geoapify, geometry, models

mcp = FastMCP("osm-static-map")


@mcp.tool()
def render_static_map(
    center_lat: float,
    center_lon: float,
    width_km: float,
    height_km: float,
    width_px: int = models.DEFAULT_WIDTH_PX,
    height_px: int = models.DEFAULT_HEIGHT_PX,
    style: str = models.DEFAULT_STYLE,
    format: str = models.DEFAULT_FORMAT,
    scale: int = models.DEFAULT_SCALE,
) -> Image:
    """Render a static OpenStreetMap image for an area and return it inline.

    Args:
        center_lat: Center latitude in decimal degrees (-90..90).
        center_lon: Center longitude in decimal degrees (-180..180).
        width_km: Width of the area to show, in kilometers (> 0).
        height_km: Height of the area to show, in kilometers (> 0).
        width_px: Output image width in pixels (1..2000). Default 800.
        height_px: Output image height in pixels (1..2000). Default 600.
        style: Map style. One of osm-carto, osm-bright, osm-bright-grey,
            osm-bright-smooth, klokantech-basic, positron, dark-matter, toner,
            toner-grey. Default osm-bright.
        format: Image format, "png" or "jpeg". Default png.
        scale: Retina scale factor, 1 or 2. Default 1.

    The kilometer extent is converted to a bounding box the service fits, so zoom is derived
    automatically. Areas whose box leaves the valid coordinate range (too large, or crossing a
    pole/antimeridian) are rejected.
    """
    request = models.MapRenderRequest(
        center_lat=center_lat,
        center_lon=center_lon,
        width_km=width_km,
        height_km=height_km,
        width_px=width_px,
        height_px=height_px,
        style=style,
        format=format,
        scale=scale,
    )
    try:
        models.validate_request(request)
        bbox = geometry.to_bounding_box(center_lat, center_lon, width_km, height_km)
        models.validate_bounding_box(bbox)
        api_key = config.get_api_key()
        params = geoapify.build_params(request, bbox)
        data, image_format = geoapify.fetch_map(params, api_key)
    except (models.ValidationError, config.MissingApiKeyError, geoapify.UpstreamError) as exc:
        raise ToolError(str(exc)) from exc

    return Image(data=data, format=image_format)


def main() -> None:
    """Run the server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
