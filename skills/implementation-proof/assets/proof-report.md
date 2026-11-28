# Implementation Proof Report

- **Scope**: `<target feature / PR / directory>`
- **Analysis Mode**: `local-repository-only`
- **Recommendation**: `READY_FOR_REVIEW` | `BLOCKED_BY_VERIFIED_ISSUES` | `ADDITIONAL_VERIFICATION_REQUIRED`

## Feature End-to-End Traceability Matrix
| Claimed Feature | Entry Point | Verified Side Effect / Persistence | Failure Path | Status |
| :--- | :--- | :--- | :--- | :--- |
| `<feature>` | `<path>:<line>` | `<real call or MISSING>` | `<handled or SWALLOWED>` | `VERIFIED` / `BROKEN` / `UNVERIFIED` |

## Findings

### [ML-PROOF-001] `<Title>`
- **Severity**: `critical` | `high` | `medium` | `low`
- **Verification Status**: `VERIFIED` | `INFERRED` | `UNVERIFIED`
- **Evidence**: `<path>:<lineStart>-<lineEnd>` — `<observation>`
- **Operational Impact**: `<what user sees vs what actually happens>`
- **Disproof Checked**: `<checked mocks/tests/middleware>`
- **Remediation**: `<concrete implementation fix>`
- **Verification Test**: `<focused test that fails before fix and passes after>`

## Known Limitations
<!-- e.g., node_modules not installed; live Azure endpoints not executed. -->
