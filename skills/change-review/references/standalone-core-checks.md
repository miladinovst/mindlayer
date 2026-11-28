# Standalone Core Verification Checks (Fallback Mode)

When `change-review` is installed **without** sibling MindLayer skills, execute these compact evidence-backed core checks directly and note in the report which specialized skills are not installed:

1. **Core Contract Check**: Cross-check every added/modified env var, queue name, container port, and partition key in changed code against IaC (`*.bicep`, `*.tf`, `Dockerfile`, workflows).
2. **Core Blast-Radius Check**: Grep for all callers/consumers of modified exported functions, HTTP routes, DB columns, and event names across the repo.
3. **Core Tenant & Auth Check**: For multi-tenant data/search/cache code, verify server-derived `tenantId` scoping; for Azure RBAC changes, confirm data-plane role (not control-plane only) is assigned.
4. **Core Implementation Check**: Verify new mutating handlers execute a real persistence/queue/SDK call rather than returning hardcoded success or swallowing errors.
5. **Core Rollback Check**: Flag any destructive DB migration (`DROP COLUMN`, `DROP TABLE`, irreversible backfill) or immutable Azure resource rename that cannot be reversed by `git revert`.
6. **Core Cost Check**: Flag new LLM/embedding calls placed inside loops, increased retrieval fan-out, or unbounded retry patterns with symbolic cost formulas.

Always append a clear **Unavailable Specialized Skills** list telling the user which deeper MindLayer skills (e.g., `npx skills add miladinovst/mindlayer --skill identity-trace`) would deepen the review.
