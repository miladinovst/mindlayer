# Intelligent Skill Routing Matrix

`change-review` selects **only** the protocols justified by the actual diff surface. Running irrelevant checks wastes context and increases false positives.

| Observed Change Signal | Routed Protocols | Explicitly `NOT_APPLICABLE` |
| :--- | :--- | :--- |
| CSS, SCSS, images, static copy, markdown docs only | None (minimal sanity check) | `cloud-contracts`, `identity-trace`, `tenant-isolation`, `ai-regression`, `cost-impact`, `rollback-plan` |
| `*.bicep`, `*.tf`, `Dockerfile`, `.github/workflows/*`, `azure-pipelines*`, `config.*`, env vars | `cloud-contracts`, `blast-radius`, `deployment-proof` | `ai-regression` (unless AI deployment changed) |
| SQL/EF/Prisma migrations, `DROP`/`ALTER`, Cosmos container or Search index schema | `rollback-plan`, `blast-radius`, `cloud-contracts`, `deployment-proof` | `identity-trace` (unless auth tables changed) |
| Auth middleware, MSAL, Entra ID, `DefaultAzureCredential`, `roleAssignments`, Microsoft Graph | `identity-trace`, `cloud-contracts`, `tenant-isolation` (if multi-tenant) | `cost-impact` |
| Search queries, RAG retrieval, Cosmos/SQL queries, Redis caches, worker payloads in multi-tenant app | `tenant-isolation`, `blast-radius` | — |
| Prompts, system instructions, model names/deployments, embeddings, chunking, agent tools | `ai-regression`, `cost-impact`, `cloud-contracts` | — |
| New feature endpoints, UI + backend feature PR, claimed end-to-end capability | `implementation-proof`, `blast-radius` | — |
| Retry loops, batch jobs, LLM calls inside loops, Cosmos cross-partition queries, scaling rules | `cost-impact`, `blast-radius` | — |
| Post-incident logs, traces, error reports | `incident-replay` | — |

## Routing Hygiene
- Always list both **Routed Protocols** and **Skipped (`NOT_APPLICABLE`) Protocols** in the report so reviewers know why checks were omitted.
- Cap deep dives on large PRs by prioritizing security/tenant boundaries, irreversible data changes, and broken cloud contracts first.
