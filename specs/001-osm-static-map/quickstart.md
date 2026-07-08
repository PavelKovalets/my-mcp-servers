# Quickstart & Validation: `osm-static-map`

How to set up, run, and validate the server end-to-end. Parameter details live in
[contracts/render_static_map.md](./contracts/render_static_map.md); this guide is about *running* it.

## Prerequisites

- `uv` (0.11+) and Python 3.12+.
- A free **Geoapify** API key from <https://myprojects.geoapify.com/>.
- Export the key:

  ```bash
  export GEOAPIFY_API_KEY="your-key-here"
  ```

## Setup

From the repo root, once the package exists (`servers/osm-static-map/`):

```bash
cd servers/osm-static-map
uv sync            # create the venv and install deps from pyproject.toml
```

## Run the quality gates (Constitution I & III)

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy src
uv run pytest            # unit + integration; network is mocked, no key needed
```

All four must pass. The test suite runs offline (the Geoapify call is mocked with `respx`).

## Run the server

```bash
uv run osm-static-map    # serves over stdio; the client attaches to it
```

### Register with an MCP client

Point the client at the server (example config shape):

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

## Validation scenarios

Invoke the `render_static_map` tool from the client and confirm each outcome.

| # | Call | Expected outcome | Verifies |
|---|------|------------------|----------|
| 1 | `center_lat=48.8584, center_lon=2.2945, width_km=2, height_km=1.5` | Inline map of central Paris (Eiffel Tower area); ~800×600 PNG | US1, FR-002/3/7/8 |
| 2 | Same center, `width_km=20, height_km=15` | A visibly more zoomed-out map than #1 | US1, FR-003/4 |
| 3 | Scenario 1 + `style="dark-matter"`, `format="jpeg"`, `width_px=1600, height_px=1200` | Dark-themed JPEG at 1600×1200 | US2, FR-005/6 |
| 4 | `center_lat=120, ...` | Clear validation error naming `center_lat` (valid −90…90); no image | US3, FR-009 |
| 5 | `width_km=0, ...` | Clear validation error naming `width_km`; no image | US3, FR-009 |
| 6 | Any valid call with `GEOAPIFY_API_KEY` unset | "configuration required" error; server still responds afterwards | US3, FR-010/11 |
| 7 | Scenario 1 + `width_px=5000` | error naming the max pixel size; **rejected, not clamped**; no image | US3 (A1) |
| 8 | `center_lat=0, center_lon=0, width_km=50000, height_km=50000` | "area too large to render" error; no HTTP call | US3 (A2) |

## Success signals

- Scenario 1 uses only the four core inputs (SC-001, SC-006). (Latency is a soft expectation only —
  a non-goal, not a verified criterion.)
- Scenarios 4–6 each return a clear message and the server keeps serving subsequent calls (SC-004).
- Scenario 3 differs visibly from scenario 1 (SC-005).
