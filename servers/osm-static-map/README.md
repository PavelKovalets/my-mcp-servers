# osm-static-map

A local [MCP](https://modelcontextprotocol.io) server that renders static OpenStreetMap images
through the [Geoapify Static Maps API](https://apidocs.geoapify.com/docs/maps/static/). It exposes a
single tool, `render_static_map`, which turns a center coordinate plus an area size in kilometers
into an inline map image.

## Setup

Requires `uv` and Python 3.12+, and a free Geoapify API key from
<https://myprojects.geoapify.com/>.

```bash
export GEOAPIFY_API_KEY="your-key-here"
uv sync
```

## Quality gates

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy src
uv run pytest          # offline; the Geoapify call is mocked
```

## Run

```bash
uv run osm-static-map  # serves over stdio
```

### Register with an MCP client

```json
{
  "mcpServers": {
    "osm-static-map": {
      "command": "uv",
      "args": ["run", "--directory", "servers/osm-static-map", "osm-static-map"],
      "env": { "GEOAPIFY_API_KEY": "your-key-here" }
    }
  }
}
```

## The `render_static_map` tool

| Parameter | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| `center_lat` | float | yes | — | −90…90 |
| `center_lon` | float | yes | — | −180…180 |
| `width_km` | float | yes | — | > 0 |
| `height_km` | float | yes | — | > 0 |
| `width_px` | int | no | 800 | 1…2000 |
| `height_px` | int | no | 600 | 1…2000 |
| `style` | str | no | `osm-bright` | allowed OSM styles |
| `format` | str | no | `png` | `png` \| `jpeg` |
| `scale` | int | no | 1 | `1` \| `2` (retina) |

The km extent is converted to a bounding box the service fits; zoom is derived automatically. Areas
whose bounding box leaves the valid coordinate range (too large, or crossing a pole/antimeridian) are
rejected with a clear error.
