# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository status

This repo holds one or more **MCP (Model Context Protocol) servers**, each self-contained under `servers/<name>/` with its own `pyproject.toml` (Python, `uv`-managed). No shared uv workspace yet — add one only when a second server justifies it. Spec Kit scaffolding lives in `.specify/` and `.claude/skills/`.

Servers:
- **`servers/osm-static-map/`** — renders static OpenStreetMap images via the Geoapify Static Maps API (`render_static_map` tool). Spec: `specs/001-osm-static-map/`.

### Per-server commands

Run from the server directory (e.g. `servers/osm-static-map/`):

```bash
uv sync                      # create venv + lockfile, install deps
uv run pytest                # tests (offline; HTTP is mocked with respx)
uv run ruff format --check . # formatting gate
uv run ruff check .          # lint gate
uv run mypy src              # type-check gate
uv run osm-static-map        # run the server over stdio
```

The four gates (format, lint, type-check, tests) must pass before a change lands on `main` (constitution v1.1.0 — locally is fine; CI is recommended, not required). `render_static_map` needs `GEOAPIFY_API_KEY` in the environment at runtime, but the test suite does not.

## How work happens here: Spec-Driven Development (SDD)

Do not jump straight to writing server code. This project is set up to build features through the Spec Kit SDD cycle, driven by the `speckit-*` skills (invoked as `/speckit-<name>`). The canonical order, with human review gates between phases:

```
specify → (clarify) → plan → tasks → (analyze) → implement
```

- `/speckit-constitution` — populate project principles (see below). Do this first; the constitution template is still unfilled.
- `/speckit-specify <description>` — create the feature spec (the *what/why*, no tech details).
- `/speckit-clarify` — optional; resolve underspecified areas before planning.
- `/speckit-plan` — produce the implementation plan and design artifacts (the *how*).
- `/speckit-tasks` — generate a dependency-ordered `tasks.md`.
- `/speckit-analyze` — optional; cross-check spec/plan/tasks for consistency before building.
- `/speckit-implement` — execute the tasks.

The bundled workflow `specify → plan → tasks → implement` with approve/reject gates is defined in `.specify/workflows/speckit/workflow.yml`.

## Feature layout and state

- Each feature lives in its own directory: `specs/NNN-short-name/` (sequential 3-digit numbering per `.specify/init-options.json` → `feature_numbering: sequential`). A feature dir accumulates `spec.md`, then `plan.md`, `tasks.md`, and optionally `research.md`, `data-model.md`, `quickstart.md`, `contracts/`, and `checklists/`.
- **The active feature is tracked in `.specify/feature.json`** (`{ "feature_directory": "specs/NNN-..." }`), *not* by the git branch name. Downstream skills resolve the feature from this file, so branch and spec-dir names are independent. `/speckit-specify` writes this file when it creates a feature.
- **Phase gating is enforced by file existence**: `plan` requires `spec.md`, `tasks`/`implement` require `plan.md`, and `implement` requires `tasks.md`. `.specify/scripts/powershell/check-prerequisites.ps1` is the validator the skills use to enforce this.

## Constitution

`.specify/memory/constitution.md` holds the project's governing principles (v1.0.0) and is referenced by `/speckit-specify` and `/speckit-plan`. The three non-negotiable principles:

1. **Code Quality** — formatting, lint, and type checks are blocking gates; single-responsibility units; documented MCP tool/resource interfaces; no dead code.
2. **Simplicity First: YAGNI → KISS → DRY** — a strict priority ladder. Build only what a spec requires; pick the simplest solution; deduplicate only on genuine recurrence. DRY never overrides YAGNI/KISS, and any added abstraction/dependency must be justified in the plan's Complexity Tracking table.
3. **Test-Driven Development (NON-NEGOTIABLE)** — Red → Green → Refactor; test tasks are ordered before the implementation they cover; tests are required, not optional.

The plan's Constitution Check gate reads this file, so keep it and these principles in sync when amending (bump the version and propagate to `.specify/templates/*`).

## Helper scripts

Spec Kit's helper scripts are PowerShell (`pwsh`) under `.specify/scripts/powershell/` (`check-prerequisites.ps1`, `create-new-feature.ps1`, `setup-plan.ps1`, `setup-tasks.ps1`, `common.ps1`). `common.ps1` locates the repo root by searching upward for `.specify/` and resolves all feature paths. These are normally invoked by the `speckit-*` skills rather than by hand.
