# ADR-0001: Project Base Architecture, Security Gates & Multi-Agent Standards

- **Date**: 2026-12-20 | **Status**: Accepted | **Project**: ai-business-agent | **Stack**: Backend Python (FastAPI / Async / DDD)

## Decision
- **Architecture Style**: `vertical-slice` | **Flow Pattern**: `service-repo`
- **Reference Architecture Anchor**: [`zhanymkanov/fastapi-best-practices`](https://github.com/zhanymkanov/fastapi-best-practices)
- **Boundary Enforcement**: ruff + mypy --strict + import-linter (pyproject.toml layer contracts)
- **File Size Policy**: `1 File = 1 Primary Responsibility`, warn at `300 LOC`, hard block at `450 LOC`.
- **Security & Git Gates**: Staged secret scanning, OWASP heuristics, Conventional Commits, and pre-push test/CVE verification via `.githooks/`.

### Selected Base Capabilities
- `solid-dry`
- `typed-errors`
- `di-core`
- `network-storage`
- `arch-lint`
- `testing-ci`
- `data-integrity`
- `i18n`
