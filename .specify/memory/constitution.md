<!--
SYNC IMPACT REPORT
==================
Version change: 1.0.0 → 1.1.0
Bump rationale: MINOR — relaxed CI enforcement. "CI MUST enforce" is now "the four gates
                MUST pass before a change lands on main; CI RECOMMENDED, may run locally"
                (solo repo). Loosening is backward-compatible (stricter CI setups still
                comply), so not a MAJOR incompatible redefinition. Touched: Principle I bullet,
                Development Workflow gate bullet, Governance compliance line.
                (v1.0.0 was the initial ratification.)
Amendment templates check: no template changes needed — plan-template's Constitution Check is
                resolved dynamically; tasks-template does not mention CI.

Principles (initial set of 3, from the template's 5 slots):
  - I.  Code Quality               (was [PRINCIPLE_1_NAME])
  - II. Simplicity First: YAGNI → KISS → DRY  (was [PRINCIPLE_2_NAME])
  - III. Test-Driven Development (NON-NEGOTIABLE)  (was [PRINCIPLE_3_NAME])
  Template slots [PRINCIPLE_4_NAME] and [PRINCIPLE_5_NAME] intentionally not used.

Sections:
  - Added: "MCP Server Standards"          (was [SECTION_2_NAME])
  - Added: "Development Workflow & Quality Gates"  (was [SECTION_3_NAME])
  - Added: "Governance"                    (concrete rules)

Templates / docs reviewed for consistency:
  - .specify/templates/plan-template.md   ✅ no change (Constitution Check gate is
                                             resolved dynamically from this file)
  - .specify/templates/spec-template.md   ✅ no change (stakeholder-facing, tech-agnostic)
  - .specify/templates/tasks-template.md  ✅ updated (tests changed from OPTIONAL to
                                             REQUIRED + tests-first, per Principle III)
  - .specify/templates/commands/*.md      ⃠ N/A (directory not present)
  - README.md                             ✅ no change needed
  - CLAUDE.md                             ✅ updated (constitution section now points to
                                             the ratified document)

Follow-up TODOs: none. Ratification date is the initial adoption date (2026-07-07).
-->

# my-mcp-servers Constitution

## Core Principles

### I. Code Quality

Code MUST be readable by the next contributor without explanation.

- Automated **formatting**, **linting**, and **type checking** MUST pass before any change
  lands on `main`. The concrete tools are chosen per server during `/speckit-plan`. Running
  them in CI is RECOMMENDED but not required; on a solo repo they MAY be enforced locally
  (e.g. a task or pre-commit hook). Either way, a change that fails a gate does not land.
- Every function, module, and MCP tool/resource MUST have a single, clear responsibility,
  and names MUST reveal intent.
- Public interfaces (MCP tool/resource/prompt definitions) MUST document their inputs,
  outputs, and error behavior. Errors are returned through the protocol, never surfaced as
  an unhandled crash.
- Dead code, commented-out code, and unused dependencies MUST NOT land on the main branch.

**Rationale**: MCP servers are integration surfaces consumed programmatically by agents.
Ambiguity, hidden state, and undocumented failure modes cost far more here than in a leaf
application, because the caller cannot ask a human what a tool meant to do.

### II. Simplicity First: YAGNI → KISS → DRY

Simplicity is enforced as a strict **priority ladder**. When these forces conflict, resolve
them in this exact order:

1. **YAGNI** — Build only what a current, accepted spec requires. No speculative features,
   configuration knobs, plugin points, or abstraction layers added "for later."
2. **KISS** — Among the solutions that satisfy the spec, choose the simplest one a new
   reader can follow without a walkthrough. Prefer boring, direct code over cleverness.
3. **DRY** — Remove duplication only once it genuinely recurs (rule of three) *and* the
   duplicates encode the same decision. DRY MUST NOT be used to justify an abstraction that
   violates YAGNI or KISS.

Any added abstraction, dependency, layer, or generalization MUST be justified in the plan's
**Complexity Tracking** table before it is written.

**Rationale**: The ordering is deliberate. Misapplied DRY is the most common source of
accidental complexity — deduplicating too early couples code that later needs to diverge,
producing abstractions that are harder to remove than the duplication they replaced.
YAGNI and KISS outrank DRY so that "don't repeat yourself" never becomes "predict the
future."

### III. Test-Driven Development (NON-NEGOTIABLE)

Every behavior change follows **Red → Green → Refactor**:

- Write a failing test that expresses the requirement, and observe it fail, **before**
  writing the implementation it covers.
- Implement the minimum code needed to make the test pass; then refactor under a green bar.
- In `tasks.md`, test tasks for a behavior MUST be ordered before the implementation tasks
  for that same behavior. Tests are **required**, not optional.
- Each user story MUST be independently testable — contract/integration tests at the MCP
  tool boundary, plus unit tests for internal logic — and MUST cover the spec's acceptance
  scenarios.
- No task, story, or feature is "done" until its tests pass in CI.

**Rationale**: TDD is the executable form of the specification. It keeps YAGNI honest (you
only write code a test demands), it makes refactoring under Principle II safe, and it turns
the acceptance scenarios in each spec into an enforced contract rather than a hope.

## MCP Server Standards

- Each server in this repository MUST be **self-contained**: independently runnable,
  independently testable, and buildable without depending on a sibling server's internals.
- Server interfaces MUST conform to the MCP protocol for tools, resources, and prompts, and
  those interfaces are the documented contract (see Principle I).
- Configuration and secrets MUST come from the environment or explicit configuration inputs,
  never hardcoded into source.
- Behavior at the tool boundary MUST be deterministic enough to test; non-determinism
  (time, network, randomness) MUST be isolated behind seams that tests can control.

## Development Workflow & Quality Gates

- All features flow through the Spec-Driven Development cycle: `specify → (clarify) → plan →
  tasks → (analyze) → implement`, with the human review gates defined in
  `.specify/workflows/speckit/workflow.yml`.
- The plan's **Constitution Check** gate MUST pass before Phase 0 research and again after
  Phase 1 design. Violations that cannot be removed MUST be recorded, with justification, in
  the plan's Complexity Tracking table.
- Task generation MUST place test tasks before their corresponding implementation tasks
  (Principle III); reviewers verify this ordering.
- The four gates — formatting, linting, type checking, and a green test suite — MUST pass
  before a change lands on `main`. They MAY run locally or in CI; CI enforcement is
  RECOMMENDED once the project is shared. A failing gate blocks the change.

## Governance

- This constitution supersedes ad-hoc practices. Where a habit and this document disagree,
  this document wins.
- **Amendments** require: a documented rationale, a version bump per the policy below, and
  propagation of the change into any dependent templates and guidance docs
  (`.specify/templates/*`, `CLAUDE.md`) in the same change.
- **Versioning policy** (semantic):
  - **MAJOR** — a principle or governance rule is removed or redefined incompatibly.
  - **MINOR** — a new principle or section is added, or existing guidance is materially
    expanded.
  - **PATCH** — clarifications, wording, or typo fixes with no change in meaning.
- **Compliance**: every plan and change MUST verify adherence to these principles.
  Unjustified complexity (Principle II) or missing tests (Principle III) block the change.
- Runtime, agent-facing operating guidance lives in `CLAUDE.md` and must stay consistent
  with this constitution.

**Version**: 1.1.0 | **Ratified**: 2026-07-07 | **Last Amended**: 2026-07-07
