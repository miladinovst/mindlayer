# Getting Started with MindLayer

MindLayer requires **no server, no API key, and no configuration wizard**. Once installed, talk to your AI coding agent in plain English.

---

## 1. Install in 10 Seconds

Install the entire MindLayer suite using the open [Skills CLI](https://skills.sh/):

```bash
npx skills add miladinovst/mindlayer
```

Or install just the flagship orchestrator:

```bash
npx skills add miladinovst/mindlayer --skill change-review
```

Or pick any single specialized skill (e.g., `cloud-contracts`):

```bash
npx skills add miladinovst/mindlayer --skill cloud-contracts
```

For manual installation paths across Claude Code, Cursor, GitHub Copilot, Gemini CLI, Codex, OpenCode, and Windsurf, see [docs/installation.md](installation.md).

---

## 2. Ask Natural-Language Engineering Questions

Open your repository in your preferred coding agent and ask:

| Goal | What to Ask | Skill Activated |
| :--- | :--- | :--- |
| Full pre-PR review | *"Review my current diff and tell me what could break before I ship."* | `change-review` |
| Change impact | *"What will break if I change the `document-events` message schema?"* | `blast-radius` |
| Code ↔ Azure drift | *"Verify that my TypeScript code matches `infra/main.bicep` and GitHub Actions."* | `cloud-contracts` |
| Auth debugging | *"Trace authentication and RBAC from our frontend to Azure AI Search."* | `identity-trace` |
| Multi-tenant safety | *"Check whether this RAG retrieval path can leak another tenant's documents."* | `tenant-isolation` |
| AI / RAG safety | *"What AI behavioral regressions could this prompt and chunking change cause?"* | `ai-regression` |
| Verify AI-written code | *"Prove that the document upload and search flow actually works end to end."* | `implementation-proof` |
| Pre-release gate | *"Generate an evidence-backed deployment assessment for release v1.4."* | `deployment-proof` |
| Cloud cost check | *"Estimate the monthly Azure OpenAI and Cosmos DB cost impact of this PR."* | `cost-impact` |
| Incident forensics | *"Reconstruct why production returned 403s after yesterday's deployment using `./incident-logs/`."* | `incident-replay` |
| Reversibility check | *"Can we safely roll back this SQL migration if deployment fails?"* | `rollback-plan` |
| Persistent context | *"Save verified architecture contracts and invariants to `.mindlayer/`."* | `system-memory` |

---

## 3. Try the Built-in Runnable Demos

MindLayer includes 7 runnable synthetic repositories under `examples/` (Demos A–G). Try running deterministic verification scripts directly right now:

```bash
# Demo A: Detect the invisible Azure AI Search env-var outage
python skills/cloud-contracts/scripts/compare_contracts.py examples/azure-rag/demo-a-invisible-outage/after

# Demo B: Detect the missing multi-tenant filter in RAG retrieval
python skills/tenant-isolation/scripts/audit_tenant_isolation.py examples/multitenant-saas/demo-b-enterprise-data-leak/after

# Demo G: Confirm zero false positives on the healthy reference system
python skills/cloud-contracts/scripts/compare_contracts.py examples/azure-rag/demo-g-healthy-system/after
```
