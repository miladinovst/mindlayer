---
name: rollback-plan
description: Determines whether proposed database migrations, infrastructure changes, API/message schema updates, secret rotations, or AI index/model changes can be safely reversed, identifying irreversible operations, broken downstream readers, backup requirements, and roll-forward strategies. Use before deploying migrations or breaking infrastructure changes.
license: MIT
metadata:
  author: mindlayer
  version: "0.1.0"
---

# Rollback Plan

**Mission**: Expose when `git revert` will **not** restore production state — identifying irreversible schema drops, destructive data transformations, immutable Azure resource replacements, and consumer/producer version skew *before* a bad deploy traps the team.

> **Safety Rule**: Never execute a rollback automatically. Produce a verified reversibility analysis and explicit human-executed recovery plan.

## When to Activate

- Reviewing database migrations (`*.sql`, Prisma, EF Core, Alembic, Flyway), Cosmos DB container changes, Azure AI Search index migrations, Bicep/Terraform destructive diffs, or API/event schema changes
- Asked "Can we safely roll back this change?" or "What happens if this deployment fails halfway?"

## When NOT to Activate

- Stateless, purely additive code or styling edits with no persistent state, schema, queue, secret, or immutable infrastructure changes

---

## Core 8-Step Protocol

### 1. Discover
Inspect all state-bearing and contract-bearing changes:
- SQL/ORM migrations (`DROP COLUMN`, `DROP TABLE`, `ALTER COLUMN` type narrowing, `NOT NULL` without default, `DELETE`/`UPDATE` data rewrites)
- IaC resource renames or immutable property changes (Cosmos DB `partitionKey`, Azure Search index fields, Key Vault soft-delete/purge, Storage account SKU/kind, Terraform `force_new`)
- Message/event schema changes (Service Bus / Event Grid payload changes while old messages remain in flight or in dead-letter queues)
- Secret/key rotation & AI model deployment retirements

### 2. Understand
Compare the **N-1 running production version** against the **N candidate version** during rolling deployments and rollback windows.

### 3. Map
Trace every active consumer (API, background worker, scheduled job, Azure AI Search indexer, Logic App) reading the modified table, column, queue payload, or index.

### 4. Investigate (Progressive Disclosure)
Read **only** the relevant reference guides:
- Database & expand-contract migration reversibility → [references/database-reversibility.md](references/database-reversibility.md)
- Azure infrastructure, messaging & search index reversibility → [references/azure-state-reversibility.md](references/azure-state-reversibility.md)
- Official verified sources → [references/official-sources.md](references/official-sources.md)

### 5. Verify
Run the deterministic rollback analyzer when Python 3 is available:

```bash
python scripts/analyze_rollback.py <target-dir>
python scripts/analyze_rollback.py <target-dir> --json
```

Cross-check every dropped/renamed column or field against all workers, services, and queries in the repository.

### 6. Challenge
- Is a `DROP COLUMN` actually the **Contract** phase of a previously deployed Expand-and-Contract migration where zero active code paths reference the column anymore? Verify across the entire repo (including background workers!) before marking safe.
- Does an automated Point-In-Time Restore (PITR) or backup snapshot exist, and what RPO data loss would restoring it cause?

### 7. Report
Use [assets/rollback-plan.md](assets/rollback-plan.md). Categorize every change as:
- **Reversible** (safe to revert code/revision directly)
- **Conditionally Reversible** (requires ordered steps or dual-write compatibility)
- **Irreversible** (requires pre-deploy backup, PITR, or **roll-forward** strategy; `git revert` will fail or lose data)

### 8. Revalidate
When authorized to refactor a dangerous migration: convert single-step destructive migration into a safe multi-phase Expand-and-Contract plan, verify active workers stay compatible with both versions, and re-run `scripts/analyze_rollback.py`.
