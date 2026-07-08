---
description: "Task list for Static OpenStreetMap Image Rendering (osm-static-map server)"
---

# Tasks: Static OpenStreetMap Image Rendering

**Input**: Design documents from `specs/001-osm-static-map/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/render_static_map.md

**Tests**: REQUIRED — Constitution Principle III (TDD, NON-NEGOTIABLE). Every behavior gets a test
written **first** and ordered before the implementation it covers (Red → Green → Refactor). This
overrides the tasks-skill default of "tests optional".

**Organization**: Grouped by user story so each story is an independently testable increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 / US2 / US3 (setup, foundational, and polish tasks carry no story label)
- All paths are relative to the repo root; the server package lives under `servers/osm-static-map/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the self-contained `osm-static-map` package and toolchain.

- [ ] T001 Create the package tree: `servers/osm-static-map/src/osm_static_map/__init__.py`, `servers/osm-static-map/tests/unit/`, `servers/osm-static-map/tests/integration/`, and an empty `servers/osm-static-map/tests/conftest.py`
- [ ] T002 Create `servers/osm-static-map/pyproject.toml`: `requires-python = ">=3.12"`, deps `mcp[cli]` + `httpx`, dev deps `pytest` + `respx` + `ruff` + `mypy`, `[project.scripts] osm-static-map = "osm_static_map.server:main"`, and `[tool.ruff]` / `[tool.mypy]` / `[tool.pytest.ini_options]` config
- [ ] T003 Run `uv sync` in `servers/osm-static-map/` to create the venv and `uv.lock` (depends on T002)
- [ ] T004 [P] Create `servers/osm-static-map/README.md` with API-key setup and the run/gate commands from `quickstart.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared modules and the server skeleton every user story builds on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T005 [P] Create `servers/osm-static-map/src/osm_static_map/models.py` with defaults (`DEFAULT_WIDTH_PX=800`, `DEFAULT_HEIGHT_PX=600`, `DEFAULT_STYLE="osm-bright"`, `DEFAULT_FORMAT="png"`, `DEFAULT_SCALE=1`) and allowed sets (`ALLOWED_STYLES`, `ALLOWED_FORMATS={"png","jpeg"}`, `ALLOWED_SCALES={1,2}`, `MAX_PX=2000`) — constants only; validation added in US3
- [ ] T006 [P] Write unit test `servers/osm-static-map/tests/unit/test_config.py`: `get_api_key()` returns the env value and raises a clear error when `GEOAPIFY_API_KEY` is unset/empty (test-first, must fail)
- [ ] T007 Create `servers/osm-static-map/src/osm_static_map/config.py`: `get_api_key()` reads `GEOAPIFY_API_KEY`, raising `MissingApiKeyError` with a clear "configuration required" message when absent (makes T006 pass)
- [ ] T008 Create `servers/osm-static-map/src/osm_static_map/server.py` skeleton: `mcp = FastMCP("osm-static-map")` and `main()` calling `mcp.run()` (stdio); no tool yet

**Checkpoint**: Package installs, imports, and starts; shared constants and config exist.

---

## Phase 3: User Story 1 - Render a map for a place and area size (Priority: P1) 🎯 MVP

**Goal**: Given center lat/lon + width/height in km (only), return an inline map image of that area.

**Independent Test**: Call `render_static_map` with the four core inputs for a known location; an
inline PNG covering that area is returned.

### Tests for User Story 1 (write first — must fail) ⚠️

- [ ] T009 [P] [US1] Unit test `servers/osm-static-map/tests/unit/test_geometry.py`: center + km → `BoundingBox` (known-value cases, latitude scaling, symmetric offsets, `cos(lat)` floor guarding division by zero at the poles)
- [ ] T010 [P] [US1] Unit test `servers/osm-static-map/tests/unit/test_geoapify_params.py`: `build_params()` yields `area=rect:min_lon,min_lat,max_lon,max_lat`, `width`/`height`, `style`, `format`, `scaleFactor`, using defaults for a 4-core-input request
- [ ] T011 [US1] Integration test `servers/osm-static-map/tests/integration/test_render_tool.py`: with `respx` mocking a `200` + PNG body, `render_static_map(center_lat, center_lon, width_km, height_km)` returns an `Image` carrying the mocked bytes and `png` format

### Implementation for User Story 1

- [ ] T012 [P] [US1] Implement `servers/osm-static-map/src/osm_static_map/geometry.py`: pure `to_bounding_box(center_lat, center_lon, width_km, height_km) -> BoundingBox` per research.md §2 (makes T009 pass)
- [ ] T013 [US1] Implement `build_params(request, bbox)` in `servers/osm-static-map/src/osm_static_map/geoapify.py` returning the Geoapify query dict (makes T010 pass)
- [ ] T014 [US1] Implement `fetch_map(params, api_key) -> tuple[bytes, str]` in `servers/osm-static-map/src/osm_static_map/geoapify.py` using `httpx.Client` GET to `https://maps.geoapify.com/v1/staticmap` (the network seam)
- [ ] T015 [US1] Implement the `render_static_map` tool in `servers/osm-static-map/src/osm_static_map/server.py` (4 core params + internal defaults): geometry → build_params → fetch_map → return `Image`; register with `@mcp.tool()` (makes T011 pass)

**Checkpoint**: MVP works — a four-input call renders an inline map. Deployable/demoable.

---

## Phase 4: User Story 2 - Customize appearance and output size (Priority: P2)

**Goal**: Expose style, format, pixel size, and retina scale as optional params with defaults.

**Independent Test**: Render the same location with and without overrides; images differ (theme,
format, pixel size) and omitting all optionals still succeeds via defaults.

### Tests for User Story 2 (write first — must fail) ⚠️

- [ ] T016 [P] [US2] Extend `servers/osm-static-map/tests/unit/test_geoapify_params.py`: overriding `style`/`format`/`scale`/`width_px`/`height_px` flows into the params, and omitted optionals use the documented defaults
- [ ] T017 [US2] Extend `servers/osm-static-map/tests/integration/test_render_tool.py`: overriding `style`, `format`, and pixel size changes the outgoing request (assert via `respx`) and the returned image format matches `format`

### Implementation for User Story 2

- [ ] T018 [US2] Add optional params `width_px`, `height_px`, `style`, `format`, `scale` (with defaults from `models.py`) to `render_static_map` and pass them into `build_params` in `servers/osm-static-map/src/osm_static_map/server.py` (makes T016/T017 pass)
- [ ] T019 [P] [US2] Document every parameter — default, valid range, and allowed enum values — in the `render_static_map` docstring in `servers/osm-static-map/src/osm_static_map/server.py` (FR-013)

**Checkpoint**: US1 + US2 work — full presentation control with sensible defaults.

---

## Phase 5: User Story 3 - Clear handling of bad input and service problems (Priority: P3)

**Goal**: Validate inputs and surface clear, actionable errors (bad input, missing key, upstream
failure) without crashing the server.

**Independent Test**: Each invalid input and the missing-key case returns a descriptive error and no
image; the server keeps serving.

### Tests for User Story 3 (write first — must fail) ⚠️

- [ ] T020 [P] [US3] Unit test `servers/osm-static-map/tests/unit/test_models.py`: `validate_request()` rejects lat∉[-90,90], lon∉[-180,180], non-positive km/px, px > `MAX_PX` (reject, not clamp), unknown `style`/`format`/`scale`, and extents whose derived bounding box exceeds valid lat/lon ranges (too large, or crossing a pole/antimeridian → reject), each with a message naming the offending field
- [ ] T021 [US3] Extend `servers/osm-static-map/tests/integration/test_render_tool.py`: invalid inputs return a tool error with no HTTP call; unset key → configuration-required error; Geoapify `401/403` → credential-rejected; timeout/`5xx` → upstream-failure; server still answers a following valid call

### Implementation for User Story 3

- [ ] T022 [US3] Implement `validate_request()` in `servers/osm-static-map/src/osm_static_map/models.py` enforcing all rules from data-model.md with clear messages (makes T020 pass)
- [ ] T023 [US3] Wire validation + error mapping into `render_static_map` in `servers/osm-static-map/src/osm_static_map/server.py`: validate before fetch; map `MissingApiKeyError` and `httpx` status/timeout errors to clear `ToolError` messages (makes T021 pass)
- [ ] T024 [P] [US3] Implement the derived-bounding-box range check: reject with a clear error when the box from `geometry` exceeds `lat ∈ [−90,90]` or `lon ∈ [−180,180]` (extent too large / crosses pole/antimeridian), per data-model.md, in `servers/osm-static-map/src/osm_static_map/models.py`

**Checkpoint**: All three stories independently functional; error paths covered.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [ ] T025 [P] Run the full gate suite from `servers/osm-static-map/`: `uv run ruff format --check .`, `uv run ruff check .`, `uv run mypy src`, `uv run pytest` — all green
- [ ] T026 [P] Update root `CLAUDE.md` with the `servers/osm-static-map` build/test/run commands (`uv sync`, ruff, mypy, pytest, `uv run osm-static-map`), replacing the "no build/test commands yet" note
- [ ] T027 [P] Walk through `quickstart.md` scenarios 1–6 against a live `GEOAPIFY_API_KEY` (or record that the mocked test suite covers them) and remove any dead code

---

## Dependencies & Execution Order

- **Setup (Phase 1)**: T001 → T002 → T003; T004 in parallel after T001.
- **Foundational (Phase 2)**: depends on Setup. Blocks all user stories. T006 before T007.
- **User Stories**: all depend on Foundational.
  - US1 (P1) has no dependency on US2/US3 and is the MVP.
  - US2 (P2) builds on the US1 tool (T018 edits the same `server.py` as T015).
  - US3 (P3) builds on the US1 tool (T023 edits `server.py`; T022/T024 edit `models.py`).
  - US2 and US3 are independent of each other except both edit `server.py` — sequence them (do not run T018 and T023 simultaneously).
- **Polish (Phase 6)**: after all desired stories.

### Within each story

- Tests are written and must FAIL before implementation.
- Pure modules (`geometry`, `models`) before the tool wiring that uses them.
- `server.py` tool edits are sequential across stories (same file).

## Parallel Opportunities

- Setup: T004 alongside T002/T003 once T001 is done.
- Foundational: T005 and T006 in parallel (different files).
- US1 tests: T009 and T010 in parallel; T012 (geometry) parallel with T013 once its test exists.
- US3: T020 (test) parallel with US3 has none else; T024 parallel with T023 only if different files (it is — `models.py` vs `server.py`), but T023 depends on T022.

## Implementation Strategy

### MVP first

1. Phase 1 (Setup) → Phase 2 (Foundational) → Phase 3 (US1).
2. **STOP and validate**: four-input render returns an inline map (quickstart scenarios 1–2).
3. Demo the MVP.

### Incremental delivery

1. Foundation ready → US1 (MVP) → validate/demo.
2. Add US2 → presentation controls → validate scenario 3.
3. Add US3 → error handling → validate scenarios 4–6.
4. Polish → gates green, docs updated.

## Notes

- [P] = different files, no incomplete-task dependency.
- Verify each test fails before implementing it (Constitution III).
- The network is mocked with `respx`; the suite needs no API key and no connectivity.
- Commit after each task or logical group (directly to `main` per project preference).
