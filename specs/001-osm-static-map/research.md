# Phase 0 Research: Static OpenStreetMap Image Rendering

All decisions below resolve the Technical Context. No open `NEEDS CLARIFICATION` items remain; the
few provider specifics that can only be confirmed against live docs (exact max image size) are called
out with a safe default and validated at runtime.

## 1. Rendering provider: Geoapify Static Maps API

**Decision**: Use `GET https://maps.geoapify.com/v1/staticmap` with an `apiKey` query parameter.

**How the km extent maps to the request**: Geoapify supports an `area=rect:lon1,lat1,lon2,lat2`
parameter. When `area` is supplied, the service auto-computes center and zoom to fit that rectangle
into the requested `width`×`height` pixels. This is a direct fit for "show this area" semantics — we
convert center + km to a bounding box and let Geoapify pick the zoom (satisfies FR-004: caller never
supplies zoom).

**Key request parameters we will expose or set**:

| Geoapify param | Source | Notes |
|----------------|--------|-------|
| `style` (required) | tool arg, default `osm-bright` | OSM-based raster styles: `osm-carto`, `osm-bright`, `osm-bright-grey`, `osm-bright-smooth`, `klokantech-basic`, `positron`, `dark-matter`, `toner`, `toner-grey`, … |
| `width` (required) | tool arg `width_px`, default `800` | pixels |
| `height` (required) | tool arg `height_px`, default `600` | pixels |
| `area` | derived from center + km | `rect:lon1,lat1,lon2,lat2` |
| `scaleFactor` | tool arg `scale`, default `1` | `1` or `2` (retina) |
| `format` | tool arg, default `png` | `png` or `jpeg` |
| `apiKey` (required) | env `GEOAPIFY_API_KEY` | never a tool arg, never hardcoded |

**Auth**: query-string `apiKey`. Read from `GEOAPIFY_API_KEY`. Missing/empty → clear "configuration
required" error before any HTTP call (FR-010). A `401`/`403` from the service → "credential rejected"
error.

**Size limits**: Geoapify caps image dimensions (free-tier caps are lower than paid). Exact current
cap must be read from live docs at implementation time; we adopt a conservative validated ceiling of
**2000 px** per side (pre-`scaleFactor`) and **reject** requests above it with a clear message naming
the maximum (decision A1 — no silent clamping). This keeps us safely inside documented limits.

**Aspect-ratio behavior**: `area` is fit *inside* `width`×`height` preserving the Web-Mercator
projection, so when the km aspect ratio differs from the pixel aspect ratio the rendered map covers
*more* than requested in one dimension — consistent with FR-003 ("cover **at least** that area").

**Alternatives considered**: local tile stitching (`staticmap` lib) — rejected by the user (needs no
key but violates OSM tile policy under load and offers fewer params); Mapbox Static Images — rejected
by the user (different token/ecosystem). Both remain viable later behind a provider seam if needed
(YAGNI: not built now).

## 2. Kilometers → geographic bounding box

**Decision**: Convert the km half-extents to degree offsets around the center using the standard
spherical approximation:

- latitude: `1° ≈ 110.574 km` → `Δlat = (height_km / 2) / 110.574`
- longitude: `1° ≈ 111.320 · cos(lat) km` → `Δlon = (width_km / 2) / (111.320 · cos(center_lat))`
- bbox = `(lon − Δlon, lat − Δlat, lon + Δlon, lat + Δlat)`

**Rationale**: Simple, dependency-free, accurate to well under a percent for city-to-region scales.
It is a pure function → ideal for direct unit tests (TDD).

**Edge handling** (decisions A2/A3, reject-not-wrap): near the poles `cos(lat) → 0` inflates `Δlon`;
floor `cos(lat)` only to avoid division by zero. After deriving the box, if it falls outside
`lat ∈ [−90, 90]` or `lon ∈ [−180, 180]` — extent too large, or crossing a pole/antimeridian — the
request is **rejected with a clear error**. No longitude wrapping and no clamping in this version;
antimeridian support is a future enhancement.

**Alternatives considered**: geodesic libraries (`geographiclib`, `pyproj`) — rejected as YAGNI for
v1; the spherical approximation is sufficient and adds no dependency.

## 3. FastMCP: tool definition, image return, transport, running

**Decision**: Build the server with `from mcp.server.fastmcp import FastMCP, Image`.

- `mcp = FastMCP("osm-static-map")`; register the tool with `@mcp.tool()` on a typed function whose
  signature *is* the parameter contract (typed args + defaults → auto-generated input schema).
- Return an inline image with `Image(data=<png bytes>, format="png")`; FastMCP encodes it as MCP
  image content (FR-008 — nothing written to disk).
- `main()` calls `mcp.run()`, which serves over **stdio** by default.
- Console entrypoint in `pyproject.toml`: `[project.scripts] osm-static-map = "osm_static_map.server:main"`.
  The client launches it via `uv run --directory servers/osm-static-map osm-static-map`.

**Rationale**: The typed tool signature gives us parameter names, types, defaults, and schema for
free (FR-005/FR-007/FR-013); `Image` is the SDK's first-class inline-image return.

**Alternatives considered**: low-level `mcp.server.Server` — rejected (more boilerplate, no benefit
here). Returning a file path / base64 string by hand — rejected (the user chose inline; `Image` is
the idiomatic path).

## 4. HTTP client: synchronous `httpx`

**Decision**: Use a synchronous `httpx.Client` inside the tool.

**Rationale**: KISS (Constitution II). This is a single-user local server doing one outbound request
per call; async buys nothing and adds event-loop/`pytest-asyncio` complexity. FastMCP runs sync tool
functions off the event loop, so blocking on the request is safe.

**Alternatives considered**: `httpx.AsyncClient` with an async tool — rejected as unnecessary
complexity; `requests` — rejected to keep one HTTP library and because `respx` mocks `httpx` cleanly.

## 5. Testing strategy (TDD)

**Decision**:

- **Unit tests** (pure, no network): `test_geometry.py` (bbox math, latitude scaling, cos-floor at
  the poles), `test_models.py` (coord range, positive sizes, px ceiling reject, out-of-range/
  antimeridian bbox reject, allowed style/format enums), and `test_geoapify_params.py` (query params
  built from inputs, incl. `area` string and defaults).
- **Integration test**: `test_render_tool.py` invokes the tool function with the Geoapify endpoint
  mocked via `respx`, asserting: (a) a valid call returns an `Image` with the mocked bytes and format;
  (b) overriding style/format/size changes the outgoing request; (c) invalid inputs and a missing key
  raise clear errors without hitting the network; (d) an upstream `500`/timeout yields a descriptive
  error.
- Tests are authored **before** the code they cover; each spec acceptance scenario maps to a test.

**Rationale**: Isolating the network behind `geoapify.py` (a `fetch` function using `httpx`) makes the
whole tool testable offline and deterministic (MCP Server Standards).

**Alternatives considered**: hitting the live API in tests — rejected (non-deterministic, needs a key,
rate-limited). Spinning up a full in-memory MCP client session — deferred; calling the tool function
directly is sufficient and simpler for v1.

## 6. Error handling

**Decision**: Validate inputs first and raise a clear error for bad input, missing/invalid key, and
upstream failures; let FastMCP surface it as a tool error result (`isError`) carrying the message.
Use `mcp.server.fastmcp.exceptions.ToolError` (or a caught `ValueError` re-raised as `ToolError`) so
the user-facing message is explicit and the server keeps running (FR-009/FR-010/FR-011).

**Rationale**: Matches the spec's "clear, actionable message; server stays up" requirement.

## 7. Tooling: uv, ruff, mypy

**Decision**: `uv` for env/deps/run; `ruff` for format + lint; `mypy` for type checking; `pytest`
(+`respx`) for tests. All four run in CI as blocking gates (Constitution I). `requires-python = ">=3.12"`.

**Rationale**: Standard, fast, uv-native toolchain; `ruff` covers formatting and linting in one tool
(KISS). `mypy` is the mature, conventional type checker and integrates simply in CI.

**Alternatives considered**: `pyright`/`ty` for typing — viable, but `mypy` chosen for maturity and
zero-surprise CI. Black + Flake8 separately — rejected in favor of single-tool `ruff`.
