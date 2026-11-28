# Database Migration Reversibility & Expand-and-Contract

## Problem Addressed
Teams frequently ship a `DROP COLUMN` or `RENAME COLUMN` migration in the same PR as application changes — or while a background worker still selects that column. Reverting the app commit does NOT bring back dropped column data, and rolling deployments fail immediately while N-1 instances still query the removed column.

## Reversibility Classification
| SQL / Schema Operation | Reversibility | Why `git revert` Fails | Safe Strategy |
| :--- | :--- | :--- | :--- |
| `ADD COLUMN ... NULL` or with safe default | **Reversible** | Usually safe for N-1 app instances (unless `SELECT *` breaks strict mappers) | Standard additive deploy |
| `DROP COLUMN` / `DROP TABLE` / `TRUNCATE` | **Irreversible** | Data is permanently destroyed; N-1 workers/revisions crash with `Invalid column name` | 3-phase Expand-and-Contract + pre-drop backup |
| `ALTER TABLE ... RENAME COLUMN` | **Irreversible (for N-1 compat)** | Breaks all running N-1 readers instantly during rolling deploy | Add new column -> dual-write + backfill -> switch readers -> drop old column in later release |
| `ALTER COLUMN` type narrowing / `SET NOT NULL` | **Conditionally Irreversible** | Lossy truncation or fails if N-1 writes NULLs | Backfill + check constraint `NOT VALID` -> switch writers -> validate |
| Data transformation `UPDATE` without backup | **Irreversible** | Original values overwritten | Snapshot/backup or store original in shadow column before cutover |

## 3-Phase Expand-and-Contract Pattern
1. **Release 1 (Expand)**: Add new column/field (nullable), deploy dual-write code, backfill historical rows.
2. **Release 2 (Switch)**: Update **all** readers (API + background workers + batch jobs + analytics) to read the new column, confirm zero references to old column.
3. **Release 3 (Contract)**: Stop writing old column, take verified snapshot/backup, then drop old column.
