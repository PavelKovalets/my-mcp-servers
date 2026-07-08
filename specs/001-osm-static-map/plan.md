# Implementation Plan: Static OpenStreetMap Image Rendering

**Branch**: `001-osm-static-map` | **Date**: 2026-07-07 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-osm-static-map/spec.md`

## Summary

Build a local MCP server (`osm-static-map`) that exposes one tool, `render_static_map`, which
turns a center coordinate plus an area size in kilometers into a rendered OpenStreetMap image
returned inline. The server is a self-contained Python package built on `mcp.server.fastmcp`,
dependency-managed with `uv`, and launched by the MCP client over stdio. Rendering delegates to the
Geoapify Static Maps API: the km extent is converted to a geographic bounding box passed as
Geoapify's `area`, and the service auto-fits center and zoom. Presentation parameters (style, format,
retina scale, output pixel size) are exposed as optional tool arguments with defaults, so a caller
can render a map with only four inputs.

## Technical Context

**Language/Version**: Python 3.12+ (3.13 available locally)

**Primary Dependencies**: `mcp[cli]` (Python MCP SDK / FastMCP), `httpx` (HTTP client). Dev:
`pytest`, `respx` (httpx mocking), `ruff` (lint + format), `mypy` (type checking).

**Storage**: N/A — stateless; no persistence. Image bytes are returned inline and not stored.

**Testing**: `pytest`; the network boundary is isolated behind a seam and mocked with `respx`. Pure
functions (km→bbox, URL/param building, validation) are unit-tested directly.

**Target Platform**: Local MCP server over **stdio**, launched by an MCP client (e.g. Claude
Desktop / Claude Code). Cross-platform (Linux/macOS/Windows).

**Project Type**: Single project — one self-contained server package under `servers/osm-static-map/`
within the multi-server monorepo.

**Performance Goals**: A typical successful render returns within **5 s** under normal network
conditions (dominated by the upstream API round-trip); local CPU/serialization overhead negligible.

**Constraints**: No hardcoded secrets — the Geoapify API key is read from `GEOAPIFY_API_KEY`. Output
dimensions must respect the provider's maximum (validated; over-ceiling requests rejected). Base map only (no overlays) for
this feature.

**Scale/Scope**: Single-user local tool. One MCP tool, ~5 small modules, unit + integration tests.
No concurrency, database, or auth of its own.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Constitution v1.0.0 — three principles plus MCP Server Standards.

- **I. Code Quality** — ✅ CI gates: `ruff format --check`, `ruff check`, `mypy`, and the test
  suite. Logic is split into single-responsibility modules (`geometry`, `geoapify`, `config`,
  `models`, `server`). The `render_static_map` tool documents every parameter, its default, valid
  range, and accepted enum values in its docstring (FR-013). No dead code lands on `main`.
- **II. Simplicity First (YAGNI → KISS → DRY)** — ✅ One server, one tool, **no** uv workspace and
  **no** provider-abstraction layer yet (only Geoapify is needed — YAGNI). Synchronous `httpx.Client`
  over async (KISS) since this is a single-user local tool. Pure helper functions are shared to avoid
  duplication only where it already recurs (DRY, applied last). No entries in Complexity Tracking.
- **III. Test-Driven Development (NON-NEGOTIABLE)** — ✅ Tests are written first and ordered before
  implementation in `tasks.md`. Pure functions (km→bbox, URL building, validation) get direct unit
  tests; the tool gets an integration test with the HTTP call mocked (`respx`). Acceptance scenarios
  from the spec map to tests. Nothing is "done" until tests pass in CI.
- **MCP Server Standards** — ✅ The server is self-contained (own `pyproject.toml`, own tests,
  independently runnable via `uv run`). The tool interface is the documented contract. Config/secrets
  come from the environment. Network access is isolated behind a single seam (a `fetch` function /
  injected client) so tests control it and the tool boundary stays deterministic.

**Result**: PASS — no violations, no justifications required.

## Project Structure

### Documentation (this feature)

```text
specs/001-osm-static-map/
├── plan.md              # This file (/speckit-plan output)
├── spec.md              # Feature specification
├── research.md          # Phase 0 output (/speckit-plan)
├── data-model.md        # Phase 1 output (/speckit-plan)
├── quickstart.md        # Phase 1 output (/speckit-plan)
├── contracts/           # Phase 1 output (/speckit-plan)
│   └── render_static_map.md
├── checklists/
│   └── requirements.md  # Spec quality checklist (already passing)
└── tasks.md             # Phase 2 output (/speckit-tasks — NOT created here)
```

### Source Code (repository root)

A dedicated, self-contained server package (the repo is a monorepo of MCP servers; each server owns
its `pyproject.toml` and lockfile — no shared workspace until a second server justifies one).

```text
servers/osm-static-map/
├── pyproject.toml               # uv project: deps mcp[cli], httpx; dev pytest, respx, ruff, mypy
├── README.md                    # how to configure the API key and run the server
├── src/
│   └── osm_static_map/
│       ├── __init__.py
│       ├── server.py            # FastMCP instance, render_static_map tool, main() entrypoint
│       ├── geometry.py          # km + center → geographic bounding box (pure)
│       ├── geoapify.py          # build request params/URL; fetch image (the network seam)
│       ├── config.py            # read GEOAPIFY_API_KEY from environment
│       └── models.py            # parameter defaults, allowed styles/formats, input validation
└── tests/
    ├── conftest.py
    ├── unit/
    │   ├── test_geometry.py     # bbox math incl. latitude scaling, edge latitudes
    │   ├── test_models.py       # validation: coord ranges, positive sizes, enum values
    │   └── test_geoapify_params.py  # query-param construction from inputs
    └── integration/
        └── test_render_tool.py  # tool end-to-end with Geoapify HTTP mocked (respx)
```

**Structure Decision**: Single self-contained package under `servers/osm-static-map/`. Logic lives
in small pure modules that are trivially unit-testable; `server.py` is a thin FastMCP adapter that
wires them together and returns an `Image`. This satisfies MCP Server Standards (self-contained,
network isolated behind `geoapify.py`) and keeps the tool testable without a live network.

## Complexity Tracking

> No Constitution Check violations. No entries required.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| _(none)_  | —          | —                                   |
