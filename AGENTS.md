# ai-business-agent — AI Agent Engineering & Security Contract

> Managed by `project-pro` (`.agents/project-profile.json`). Rules carry enforcement tags: `[type]`, `[lint]`, `[check]`, `[prose]`.

## 1. Architectural Profile
- **Product Category**: `Web Application / SaaS Portal (SPA / SSR / Dashboard)` (`web-app`)
- **Stack**: Backend Python (FastAPI / Async / DDD)
- **Architecture**: `vertical-slice` | **Flow / State Pattern**: `service-repo`
- **Gold-Standard Reference Repo**: [zhanymkanov/fastapi-best-practices](https://github.com/zhanymkanov/fastapi-best-practices)
- **Enabled Capabilities**: `solid-dry`, `typed-errors`, `di-core`, `network-storage`, `arch-lint`, `testing-ci`, `data-integrity`, `i18n`

## 2. Canonical Commands
- **Build**: `python3 -m compileall src`
- **Run All Tests**: `pytest`
- **Run Single Test**: `pytest tests/modules/<module>/test_<name>.py -k '<test_fn>'`
- **Lint & Typecheck**: `ruff check . && ruff format --check . && mypy --strict src`
- **Security Audit**: `pip-audit`

## 3. Layer & Module Dependency Rules
- `[check]` **Slice Flow**: `shared/core -> features/<slice> -> app`; cross-feature imports via public entrypoints only.
- `[type]` **Boundary Isolation**: Keep transport DTOs separate from UI state.
- `[lint]` **i18n**: Catalog `GNU gettext + Babel (pybabel) + Accept-Language Middleware` (locales: `vi, en`); zero hardcoded UI strings.
- `[check]` **Boundary Enforcement**: ruff + mypy --strict + import-linter (pyproject.toml layer contracts)

## 4. Coding Standards Checklist
1. `[lint]` **File Split**: 1 responsibility per file (`> 300 LOC` WARN, `> 450 LOC` FAIL). Touch only required files.
2. `[type]` **Modeling & Purity**: Separate `*Dto`, `*Entity`, `Domain`, and `*UiState`; sealed states over boolean flags.
3. `[lint]` **No Leftovers & Security**: Zero hardcoded secrets, parameterized SQL, validated input, no `--no-verify`.
4. `[check]` **Tests**: Run `Single Test` -> Lint & Typecheck -> `audit` until green.

## 5. Scoped Rules & Docs (Read on Demand)
- Map & Lessons: [`.agents/CODEBASE_MAP.md`](./.agents/CODEBASE_MAP.md) | [`.agents/memory/lessons.md`](./.agents/memory/lessons.md)
- Rules: [`execution`](./.agents/rules/execution-harness.md) | [`security`](./.agents/rules/security-gate.md) | [`domain`](./.agents/rules/domain-layer.md) | [`data`](./.agents/rules/data-layer.md) | [`presentation`](./.agents/rules/presentation-layer.md) | [`i18n`](./.agents/rules/i18n-localization.md) | [`category`](./.agents/rules/product-category.md)
- ADR: [`docs/architecture/ADR-0001-architecture.md`](./docs/architecture/ADR-0001-architecture.md)
- Agent working method: agent-team skill (optional)

## 7. Data Integrity — Never Invent Values
- `[prose]` Every number, limit, price, quota, context length, version, flag or model id in code, fixtures, docs and reports must come from a verifiable source (CLI `--help`/output, official docs, API response). Leave unknown fields empty/`nil`; never guess defaults.
- `[prose]` Test fixtures for CLI/API parsers are **recorded from real runs** (note CLI name + version + date), not hand-written (except synthetic malformed edge cases).
- `[check]` Reports state only verified tool output (real test counts); anything unverified is labelled "not verified".
