# Rollback & Reversibility Assessment

- **Scope**: `<migration / PR / release>`
- **Reversibility Verdict**: `SAFE_TO_REVERT` | `REQUIRES_ORDERED_ROLLBACK` | `IRREVERSIBLE_REQUIRES_ROLL_FORWARD_OR_BACKUP`
- **Notice**: MindLayer never executes rollbacks automatically.

## Change Reversibility Breakdown
| Change | File / Locator | Classification | Active Consumer Breakage | Backup Required |
| :--- | :--- | :--- | :--- | :--- |
| `<change>` | `<path>:<line>` | `REVERSIBLE` / `CONDITIONAL` / `IRREVERSIBLE` | `<consumer path or none>` | `YES` / `NO` |

## Findings

### [ML-ROLLBACK-001] `<Title>`
- **Severity**: `critical` | `high` | `medium`
- **Verification Status**: `VERIFIED` | `INFERRED` | `UNVERIFIED`
- **Evidence**: `<migration path>:<line>` + `<dependent consumer path>:<line>`
- **Why `git revert` Fails**: `<exact technical explanation>`
- **Safer Strategy**: `<expand-and-contract / index alias / dual-write>`

## Ordered Rollback / Recovery Sequence
1. `<step 1 — stop writers / shift traffic>`
2. `<step 2 — revert app or apply roll-forward fix / restore backup>`
3. `<step 3 — post-recovery verification>`
