# Tool Contract: `render_static_map`

The single MCP tool exposed by the `osm-static-map` server. This is the feature's external contract
(MCP Server Standards: the tool interface is the documented contract).

## Summary

Render a static OpenStreetMap image for a geographic area defined by a center coordinate and a size
in kilometers, returned inline as an image.

## Input schema

Parameter names, types, defaults, and constraints (see [data-model.md](../data-model.md)).

| Parameter | Type | Required | Default | Constraint |
|-----------|------|----------|---------|-----------|
| `center_lat` | number | yes | — | −90 … 90 |
| `center_lon` | number | yes | — | −180 … 180 |
| `width_km` | number | yes | — | > 0 |
| `height_km` | number | yes | — | > 0 |
| `width_px` | integer | no | 800 | 1 … 2000 |
| `height_px` | integer | no | 600 | 1 … 2000 |
| `style` | string | no | `"osm-bright"` | one of the allowed OSM styles |
| `format` | string | no | `"png"` | `png` \| `jpeg` |
| `scale` | integer | no | 1 | `1` \| `2` |

Allowed `style` values (initial set): `osm-carto`, `osm-bright`, `osm-bright-grey`,
`osm-bright-smooth`, `klokantech-basic`, `positron`, `dark-matter`, `toner`, `toner-grey`. The exact
list is fixed in `models.py` and echoed in the tool docstring.

**Minimal call** (all optionals defaulted):

```json
{ "center_lat": 48.8584, "center_lon": 2.2945, "width_km": 2, "height_km": 1.5 }
```

## Output

**Success** → an MCP image content block (PNG/JPEG per `format`) rendered inline; no file written.

The image covers **at least** the requested `width_km` × `height_km` centered on
(`center_lat`, `center_lon`). When the km aspect ratio differs from the pixel aspect ratio, coverage
is larger in one dimension (never smaller).

## Errors

Returned as a tool error result (`isError: true`) with a human-readable message; the server keeps
running.

| Case | Message intent |
|------|----------------|
| `center_lat`/`center_lon` out of range | names the field and the valid range |
| `width_km`/`height_km`/`width_px`/`height_px` ≤ 0 | names the field and the rule |
| `width_px`/`height_px` above the provider ceiling | names the maximum; **rejected, not clamped** |
| extent too large, or box crosses a pole/antimeridian | states the area cannot be rendered; no HTTP call |
| unknown `style`/`format`/`scale` | lists the accepted values |
| `GEOAPIFY_API_KEY` missing/empty | states that configuration is required |
| provider rejects the key (`401`/`403`) | states the credential was rejected |
| provider timeout / `5xx` / other failure | describes the upstream failure |

## Behavioral contract (acceptance mapping)

- Calling with only the four core inputs succeeds using defaults → **US1 / FR-007**.
- Overriding `style`, `format`, or pixel size changes the output correspondingly → **US2 / FR-005**.
- Zoom is never a parameter; it is derived from the km extent via the bounding box → **FR-004**.
- Every invalid input and the missing-key case return a clear error and do not crash → **US3 / FR-009..FR-011**.
