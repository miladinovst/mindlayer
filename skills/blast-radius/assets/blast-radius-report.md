# Blast Radius Analysis Report

- **Change Scope**: `<PR / commit / files / symbols>`
- **Analysis Mode**: `local-repository-only` | `hybrid-local-and-authorized-cloud`
- **Impact Level**: `critical` | `high` | `medium` | `low` *(evidence-based, never arbitrary percentages)*

## Direct Impact
| Component | Relationship | Status | Evidence |
| :--- | :--- | :--- | :--- |
| `<component>` | `<CALLS / READS_FROM / ...>` | `VERIFIED` / `INFERRED` | `<path>:<line>` |

## Indirect (Transitive) Impact
- `<origin> -> <hop-1> -> <hop-2>` (`<status>`, `<evidence>`)

## Breaking Contracts & Affected Business Invariants
- **[ML-BLAST-001]** `<Title>` (`<severity>` | `<status>`) — `<evidence>`

## Required Tests & Deployment Prerequisites
1. `<exact test suite or contract verification>`
2. `<deployment ordering prerequisite>`

## Unknown Dependencies & Uncertainty Reduction
- **Unknown**: `<e.g., external API consumers or Power Automate flows not in this repo>`
- **Verification Action**: `<specific read-only check to confirm>`
