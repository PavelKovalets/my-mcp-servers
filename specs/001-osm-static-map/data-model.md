# Phase 1 Data Model: Static OpenStreetMap Image Rendering

The server is stateless; these "entities" are in-memory value objects that flow through a single tool
call. There is no persistence and no relationships beyond one request producing one image.

## MapRenderRequest

The validated inputs to `render_static_map`. Fields map 1:1 to the tool parameters.

| Field | Type | Required | Default | Validation |
|-------|------|----------|---------|-----------|
| `center_lat` | float | yes | — | −90 ≤ value ≤ 90 |
| `center_lon` | float | yes | — | −180 ≤ value ≤ 180 |
| `width_km` | float | yes | — | > 0 |
| `height_km` | float | yes | — | > 0 |
| `width_px` | int | no | `800` | 1 ≤ value ≤ 2000; over the provider ceiling → **reject with error** |
| `height_px` | int | no | `600` | 1 ≤ value ≤ 2000; over the provider ceiling → **reject with error** |
| `style` | str (enum) | no | `"osm-bright"` | one of the allowed Geoapify OSM styles |
| `format` | str (enum) | no | `"png"` | one of `png`, `jpeg` |
| `scale` | int (enum) | no | `1` | one of `1`, `2` (retina) |

**Notes**
- The four core inputs (`center_lat`, `center_lon`, `width_km`, `height_km`) are required; everything
  else falls back to a default (FR-007).
- Validation runs before any network call; the first invalid field yields a clear error naming it
  (FR-009).
- Allowed `style` values are a fixed enumerated set defined in `models.py`; an unknown value is
  rejected with the accepted list (spec edge case, FR-013).

## BoundingBox

Derived from `MapRenderRequest` by the pure `geometry` function; never supplied by the caller.

| Field | Type | Meaning |
|-------|------|---------|
| `min_lon` | float | west edge (`center_lon − Δlon`) |
| `min_lat` | float | south edge (`center_lat − Δlat`) |
| `max_lon` | float | east edge (`center_lon + Δlon`) |
| `max_lat` | float | north edge (`center_lat + Δlat`) |

**Derivation** (see research.md §2): `Δlat = (height_km/2)/110.574`;
`Δlon = (width_km/2)/(111.320·cos(center_lat))` with `cos(center_lat)` floored to avoid division by
zero at the poles. Serialized for Geoapify as `rect:min_lon,min_lat,max_lon,max_lat`.

**Range rejection**: if the derived box falls outside `lat ∈ [−90, 90]` or `lon ∈ [−180, 180]` — i.e.
the extent is too large, or it crosses a pole or the antimeridian — the request is **rejected with a
clear error** (no clamping, no longitude wrapping in this version).

## RenderedMapImage

The tool's successful output, returned inline (FR-008).

| Field | Type | Meaning |
|-------|------|---------|
| `data` | bytes | raw image bytes from the provider |
| `format` | str | `png` or `jpeg`, matching the request |

Returned to the client as an MCP image content block via FastMCP's `Image`.

## ServiceConfiguration

Server configuration sourced from the environment (never hardcoded; FR-010).

| Field | Type | Source | Validation |
|-------|------|--------|-----------|
| `api_key` | str | env `GEOAPIFY_API_KEY` | non-empty; absence → "configuration required" error |

## Error outcomes (not persisted, but part of the contract)

| Condition | Result |
|-----------|--------|
| Coordinate out of range / non-positive size / bad enum | validation error naming the field |
| Requested pixels above provider ceiling | validation error naming the maximum (**reject**, no clamp) |
| Derived box out of range (extent too large, or crosses pole/antimeridian) | validation error, no HTTP call |
| Missing/empty `GEOAPIFY_API_KEY` | "configuration required" error, no HTTP call |
| Provider `401`/`403` | "credential rejected" error |
| Provider timeout / `5xx` / other non-success | "upstream render failed" error with status/detail |

In every error case the server continues running to serve the next request (FR-011).
