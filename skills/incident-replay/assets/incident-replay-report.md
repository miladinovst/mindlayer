# Incident Replay & Root-Cause Report

- **Incident Reference**: `<ID / date>`
- **Analysis Mode**: `exported-artifacts` | `local-repository-only`
- **Root Cause Status**: `VERIFIED` | `INFERRED` | `UNVERIFIED`

## Normalized UTC Timeline
| Timestamp (UTC) | Category | Source | Event Summary |
| :--- | :--- | :--- | :--- |
| `<ISO-8601Z>` | `change` / `symptom` / `recovery` | `<file:line>` | `<redacted event>` |

## Hypotheses & Evidence Matrix
| Hypothesis | Status | Supporting Evidence | Contradictory Evidence |
| :--- | :--- | :--- | :--- |
| `<hypothesis>` | `VERIFIED` / `INFERRED` / `CONTRADICTED` | `<citations>` | `<citations or none>` |

## Verified Root Cause (Only If Proven)
<!-- State concrete mechanism or explicitly mark UNVERIFIED and list missing telemetry. -->

## Missing Information
- `<exact log/query/snapshot needed to close remaining gaps>`

## Corrective Actions & Regression Prevention
1. **Immediate Fix**: `<remediation>`
2. **Regression Test**: `<synthetic test that reproduces this exact failure mode>`
