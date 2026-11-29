# Dated Audits

Point-in-time analyses of the House of Sak repository. Each document records
what was true on its measurement date; none of them is a live status report.
The live status lives in [`../PLAN.md`](../PLAN.md), the root
[`README.md`](../../README.md), and the `docs/metrics-snapshot.json` snapshot.

## Coverage series

Five consecutive runs of the same analysis, each re-verifying the previous
finding and asking one new question.

| Date | Branch coverage | Uncovered statements | Partial branches |
| :--- | ---: | ---: | ---: |
| [2026-08-26](test-coverage-audit-2026-08-26.md) | 96.018% | 168 | 149 |
| [2026-08-27](test-coverage-audit-2026-08-27.md) | 95.849% | 213 | 170 |
| [2026-08-28](test-coverage-audit-2026-08-28.md) | 95.862% | 213 | 170 |
| [2026-08-31](test-coverage-audit-2026-08-31.md) | 96.211% | 191 | 156 |
| [2026-09-01](test-coverage-audit-2026-09-01.md) | 96.211% | 191 | 156 |

The most recent measurement is **96.21%** branch coverage. The standing findings
worth carrying forward: the suite is **not hermetic** (`tests/test_cli.py` reaches
the public npm registry mid-run), and the 96% discipline has historically applied
only to the core package rather than the whole repository.

## Security series

| Date | Document | Scope |
| :--- | :--- | :--- |
| 2026-07-11 | [security_audit_2026-07-11.md](security_audit_2026-07-11.md) | First hardening round |
| 2026-07-12 | [security_audit_2026-07-12.md](security_audit_2026-07-12.md) | Follow-up round |

## Other

| Date | Document | Scope |
| :--- | :--- | :--- |
| 2026-08-08 | [repo-audit-2026-08-08.md](repo-audit-2026-08-08.md) | Whole-repository audit |
| 2026-11-19 | [../workflow-dependency-security-audit-2026-11-19.md](../workflow-dependency-security-audit-2026-11-19.md) | Workflow dependency supply chain |
