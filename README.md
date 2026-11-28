<p align="center">
  <img src="assets/mindlayer-banner.jpg" alt="MindLayer — Know what breaks before you ship." width="100%" />
</p>

<p align="center">
  <strong>AI can write code. MindLayer helps verify what that code will do to your system.</strong><br/>
  <em>Engineering intelligence for AI coding agents — delivered as portable, zero-backend Agent Skills.</em>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-38BDF8.svg?style=flat-square" alt="MIT License"></a>
  <a href="https://agentskills.io/specification"><img src="https://img.shields.io/badge/standard-Agent%20Skills-6366F1.svg?style=flat-square" alt="Agent Skills Open Standard"></a>
  <a href=".github/workflows/validate.yml"><img src="https://img.shields.io/badge/validation-12%20skills%20%7C%2056%20evals-A855F7.svg?style=flat-square" alt="12 Skills | 56 Evals"></a>
  <img src="https://img.shields.io/badge/runtime-local--first%20%7C%20zero%20telemetry-0EA5E9.svg?style=flat-square" alt="Local-First | Zero Telemetry">
  <img src="https://img.shields.io/badge/dependencies-Python%203%20stdlib%20only-10B981.svg?style=flat-square" alt="Python 3 Stdlib Only">
</p>

---

## The Problem

Modern AI coding agents can ship features in minutes — and still break production silently.

A pull request can **compile cleanly**, **pass every unit test**, and **pass IaC template validation**, yet still trigger:

- **Invisible production outages** — `src/config.ts` reads `AZURE_SEARCH_ENDPOINT` while `infra/app.bicep` sets `SEARCH_ENDPOINT`.
- **Silent cross-tenant data leaks** — Authentication passes (`200 OK`), while a refactored RAG query drops its `tenantId` OData filter and feeds another customer's documents to the LLM.
- **Data-plane `403 Forbidden` failures** — Managed Identity acquires a valid Entra ID token, but IaC granted control-plane `Search Service Contributor` instead of data-plane `Search Index Data Reader`.
- **Impossible rollbacks** — A SQL migration drops a column an active background worker still selects; `git revert` cannot restore deleted production data.
- **Runaway AI cloud bills** — An agent loop adds 5 extra LLM calls and 5 redundant embedding calls per request while every functional test stays green.
- **Fake implementations** — An upload route returns `202 Accepted { status: "queued" }` without ever persisting data or dispatching to Service Bus.

Existing tools verify **one layer in isolation** (unit tests mock the cloud; IaC linters ignore application code; PR bots emit prose opinions without proof). **MindLayer verifies the seams between them — directly inside your coding agent before you ship.**

---

## Quick Install (10 Seconds)

No hosted backend. No extra LLM API key. No mandatory MCP server. Zero telemetry.

### Install with the open [Skills CLI](https://skills.sh/)

```bash
# Install all 12 MindLayer skills (interactive selection)
npx skills add miladinovst/mindlayer

# Install globally across all your projects
npx skills add -g miladinovst/mindlayer

# Install only the flagship change-review orchestrator
npx skills add miladinovst/mindlayer --skill change-review

# Install any individual specialized skill
npx skills add miladinovst/mindlayer --skill cloud-contracts
```

### Or copy directly into your agent's skill directory

Every directory in [`skills/`](skills/) is **100% self-contained**:

```bash
git clone https://github.com/miladinovst/mindlayer.git
mkdir -p .agents/skills
cp -r mindlayer/skills/* .agents/skills/
```

| Coding Agent | Project-Local Path | Global Path | Status |
| :--- | :--- | :--- | :--- |
| **Claude Code** | `.claude/skills/<name>/` | `~/.claude/skills/<name>/` | Docs-verified |
| **Cursor** | `.cursor/skills/<name>/` or `.agents/skills/` | `~/.cursor/skills/<name>/` | Docs-verified |
| **GitHub Copilot** | `.github/skills/<name>/` or `.agents/skills/` | `~/.copilot/skills/<name>/` | Docs-verified |
| **Gemini CLI** | `.gemini/skills/<name>/` or `.agents/skills/` | `~/.gemini/skills/<name>/` | Docs-verified |
| **OpenAI Codex** | `.codex/skills/<name>/` or `.agents/skills/` | `~/.codex/skills/<name>/` | Docs-verified |
| **OpenCode** | `.opencode/skills/<name>/` or `.agents/skills/` | `~/.config/opencode/skills/<name>/` | Docs-verified |
| **Windsurf** | `.windsurf/skills/<name>/` | `~/.codeium/windsurf/skills/<name>/` | Docs-verified |

> Full installation details & honest verification boundaries: [docs/installation.md](docs/installation.md) · [docs/compatibility.md](docs/compatibility.md)

---

## Just Ask in Plain English

After installing, there is **no DSL or command syntax to learn**:

```text
"Review my current diff and tell me what could break before I ship."
"Verify that this PR does not break our Azure Bicep or GitHub Actions contracts."
"Trace authentication from our frontend to Azure AI Search — why do we get 403?"
"Check whether this RAG implementation can expose another tenant's documents."
"Estimate the monthly Azure OpenAI cost impact of this agent workflow."
"Can we safely roll back this SQL migration if deployment fails?"
"Prove that the document upload feature actually works end to end."
"Reconstruct why production failed after yesterday's deployment from ./incident-logs/."
```

---

## Real Example: Catching the Invisible Outage

Given a seemingly harmless TypeScript refactor (`examples/azure-rag/demo-a-invisible-outage/after`):

```bash
python skills/cloud-contracts/scripts/compare_contracts.py \
  examples/azure-rag/demo-a-invisible-outage/after
```

```text
MindLayer Cloud Contracts | Scope: examples/azure-rag/demo-a-invisible-outage/after
Recommendation: BLOCKED_BY_VERIFIED_ISSUES (verified=1, total=1)

[ML-CONTRACT-001] (HIGH | VERIFIED) Environment variable contract mismatch: 'AZURE_SEARCH_ENDPOINT' vs 'SEARCH_ENDPOINT'
  - src/config.ts:7 -> Application reads environment variable 'AZURE_SEARCH_ENDPOINT' (fallback=False).
  - infra/app.bicep:15 -> Infrastructure supplies similarly named variable 'SEARCH_ENDPOINT' instead of 'AZURE_SEARCH_ENDPOINT'.
  Remediation: Align the variable name across src/config.ts and infra/app.bicep.
```

Both sides of the mismatch are cited with exact paths, line numbers, verification status, and remediation — while running the same check on our healthy reference app (`demo-g-healthy-system`) produces **0 findings (`NO_ISSUES_DETECTED`)**.

---

## How MindLayer Works

```mermaid
flowchart LR
    Diff["Diff / PR / Prompt"] --> Agent["Host Coding Agent\n(Claude Code · Cursor · Copilot · Codex · Gemini CLI)"]
    Agent --> CR["change-review\n(Intelligent Router)"]
    CR --> Spec["11 Specialized Skills\nProgressive Disclosure"]
    Spec --> Det["Deterministic Python 3 Scripts\n(stdlib-only · read-only · path-safe)"]
    Spec --> ETG["Engineering Truth Graph\n(JSON / JSONL · No Graph DB)"]
    Det --> Proto["Unified Evidence Protocol\nVERIFIED · INFERRED · UNVERIFIED · CONTRADICTED"]
    ETG --> Proto
    Proto --> Out["Evidence-Backed Findings & Release Verdict"]
```

Every skill follows the **8-Step MindLayer Engineering Workflow**:
`Discover` → `Understand` → `Map` → `Investigate` → `Verify` → `Challenge (Disproof)` → `Report` → `Revalidate`

---

## The 12 Revolutionary Skills

Each skill solves a distinct high-cost engineering failure mode and can be installed **independently** or orchestrated by `change-review`. Deep initial specialization covers **Microsoft & Azure** (Azure AI / Microsoft Foundry, Container Apps, Functions, Cosmos DB, AI Search, Service Bus, Entra ID, Microsoft Graph, Bicep/Terraform, GitHub Actions, Azure DevOps), with a cloud-agnostic schema built for future AWS, GCP, and Kubernetes expansion.

| # | Skill | Problem It Solves | Deterministic Script |
| :---: | :--- | :--- | :--- |
| **01** | [`blast-radius`](skills/blast-radius/SKILL.md) | Traces direct, indirect, and transitive impact across services, queues, schemas, invariants, and tests | `analyze_blast_radius.py` |
| **02** | [`cloud-contracts`](skills/cloud-contracts/SKILL.md) | Detects code ↔ Bicep/Terraform/Docker/CI mismatches (env vars, ports, queues, Cosmos PKs, Search schemas) | `compare_contracts.py` |
| **03** | [`identity-trace`](skills/identity-trace/SKILL.md) | Traces Entra ID, OAuth 2.0, OBO, Graph & Managed Identity chains; separates auth vs. data-plane RBAC 403s | `trace_identity.py` |
| **04** | [`tenant-isolation`](skills/tenant-isolation/SKILL.md) | Detects missing multi-tenant filters across RAG / Azure AI Search, Cosmos DB, SQL, Redis caches, and queues | `audit_tenant_isolation.py` |
| **05** | [`ai-regression`](skills/ai-regression/SKILL.md) | Diffs prompts, models, embeddings, chunking & tool schemas; builds Foundry / RAG evaluation plans without fake scores | `diff_ai_surface.py` |
| **06** | [`implementation-proof`](skills/implementation-proof/SKILL.md) | Proves features work end to end; catches hardcoded 200/202 stubs, swallowed errors, unwired UI, and bad SDK imports | `check_implementation.py` |
| **07** | [`deployment-proof`](skills/deployment-proof/SKILL.md) | Produces evidence-backed release assessments (`READY_FOR_REVIEW` / `BLOCKED` / `ADDITIONAL_VERIFICATION_REQUIRED`) | `verify_release.py` |
| **08** | [`cost-impact`](skills/cost-impact/SKILL.md) | Detects LLM/embedding loops & cloud consumption spikes with transparent scenarios or symbolic formulas (never invents prices) | `estimate_cost.py` |
| **09** | [`incident-replay`](skills/incident-replay/SKILL.md) | Normalizes exported logs/traces to UTC, redacts secrets, separates temporal correlation from causation | `build_timeline.py` |
| **10** | [`rollback-plan`](skills/rollback-plan/SKILL.md) | Exposes irreversible SQL/IaC/index changes that `git revert` cannot undo and plans expand-and-contract migrations | `analyze_rollback.py` |
| **11** | [`system-memory`](skills/system-memory/SKILL.md) | Persists opt-in, provenance-backed architectural facts in `.mindlayer/` with automatic SHA-256 staleness detection | `memory_store.py` |
| **12** | [`change-review`](skills/change-review/SKILL.md) | **Flagship Orchestrator** — intelligently routes only relevant skills per diff (works standalone with graceful fallback) | `route_review.py` |

---

## Core Innovations

### 1. Engineering Truth Graph (ETG)
A portable, database-free JSON/JSONL knowledge representation (`schemas/graph.schema.json`) where **every edge requires verifiable evidence** and carries an explicit epistemic state (`VERIFIED`, `INFERRED`, `UNVERIFIED`, `STALE`, `CONTRADICTED`). Supports partial graphs, reverse/transitive blast-radius traversal, cycle detection, SHA-256 staleness checks, and before/after snapshot diffs via [`scripts/etg.py`](scripts/etg.py).

→ Full specification: [docs/engineering-truth-graph.md](docs/engineering-truth-graph.md)

### 2. Unified Engineering Evidence Protocol
Severity (`critical`, `high`, `medium`, `low`, `informational`) and verification status (`VERIFIED`, `INFERRED`, `UNVERIFIED`, `CONTRADICTED`, `NOT_APPLICABLE`) are **strictly separated** (`schemas/finding.schema.json`). Every critical or high candidate must survive a mandatory **Challenge (disproof)** step checking for compensating controls before being reported as a verified blocker.

→ Full protocol: [docs/evidence-protocol.md](docs/evidence-protocol.md)

---

## 7 Runnable Demonstration Scenarios

All scenarios under [`examples/`](examples/) are clearly labeled **synthetic reference repositories** with `before/`, `after/`, `fixed/`, `expected-finding.json`, and runnable `regression_test.py`:

| Demo | Scenario | Primary Skill | Run Locally |
| :---: | :--- | :--- | :--- |
| **A** | Invisible Production Outage (env var drift) | `cloud-contracts` | `python -m unittest examples/azure-rag/demo-a-invisible-outage/regression_test.py` |
| **B** | Enterprise Data Leak (missing RAG tenant filter) | `tenant-isolation` | `python -m unittest examples/multitenant-saas/demo-b-enterprise-data-leak/regression_test.py` |
| **C** | Unexpected Cloud Bill (per-chunk LLM + embed loop) | `cost-impact` | `python -m unittest examples/azure-rag/demo-c-unexpected-cloud-bill/regression_test.py` |
| **D** | Impossible Rollback (SQL `DROP COLUMN` + active worker) | `rollback-plan` | `python -m unittest examples/event-driven-system/demo-d-impossible-rollback/regression_test.py` |
| **E** | Fake Implementation (hardcoded `202 Accepted` upload) | `implementation-proof` | `python -m unittest examples/event-driven-system/demo-e-fake-implementation/regression_test.py` |
| **F** | Identity Failure (control-plane vs data-plane RBAC 403) | `identity-trace` | `python -m unittest examples/microsoft-graph-app/demo-f-identity-failure/regression_test.py` |
| **G** | Healthy Reference System (**false-positive control**) | All auditors | `python -m unittest examples/azure-rag/demo-g-healthy-system/regression_test.py` |

---

## MindLayer Bench & Deterministic Verification

[`evals/`](evals/) ships **56 structured evaluation cases** across `activation` (12), `correctness` (18), `false-positives` (10), `cross-layer` (10), and `adversarial` (6).

```bash
python scripts/validate_skills.py            # Agent Skills spec & self-containment check
python scripts/validate_schemas.py           # 6 JSON schemas + demo finding validation
python -m unittest discover -s tests -v      # Full deterministic unit & security test suite
python evals/run_deterministic_bench.py      # 56-case MindLayer Bench structural & script runner
```

> **Honest Benchmarking Policy**: Deterministic validation and script checks are executed locally and in CI. Live LLM / multi-agent model evaluations (Claude Code, Cursor, GitHub Copilot, Codex, Gemini CLI) are explicitly marked `not_run` until executed under controlled A/B conditions — MindLayer never publishes fabricated AI benchmark results. See [evals/README.md](evals/README.md).

---

## Security & Privacy Guarantees

- **Untrusted-input defense**: All inspected code, comments, READMEs, logs, and commit messages are treated as potentially adversarial; embedded prompt-injection overrides are rejected.
- **Read-only by default**: Skills and scripts inspect without modifying repositories, running arbitrary repo scripts, or executing cloud operations unless explicitly authorized.
- **Zero telemetry & local-first**: No analytics, no hidden outbound requests, and no MindLayer-hosted services.
- **No secret collection**: Tokens and keys are never requested, logged, or written to `.mindlayer/` (validated by deterministic redaction and secret-rejection tests).
- **Explicit limitations**: Offline analysis cannot observe out-of-band Azure Portal ("ClickOps") edits, live Key Vault secret values, or external repositories; MindLayer always discloses `analysisMode: local-repository-only`.

→ Full threat model: [docs/security-model.md](docs/security-model.md)

---

## Documentation & Roadmap

- [Getting Started](docs/getting-started.md) · [Installation](docs/installation.md) · [Compatibility Matrix](docs/compatibility.md)
- [Architecture](docs/architecture.md) · [Engineering Truth Graph](docs/engineering-truth-graph.md) · [Evidence Protocol](docs/evidence-protocol.md)
- [Competitive Landscape](docs/competitive-landscape.md) · [Skill Authoring Guide](docs/skill-authoring.md) · [Security Model](docs/security-model.md)
- [Product Roadmap](docs/product-roadmap.md) (CI/CD SARIF integration, AWS/GCP/K8s expansion, enterprise federation)

---

## Contributing & License

Contributions — new skills, AWS/GCP/Kubernetes references, false-positive test cases, and benchmark scenarios — are warmly welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

Licensed under the [MIT License](LICENSE).

<sub><strong>Independent Project Disclaimer:</strong> MindLayer is an independent open-source project and is not affiliated with, sponsored by, or endorsed by Microsoft Corporation or any cloud provider. Product names such as Azure, Microsoft Entra ID, Microsoft Foundry, Microsoft Graph, and GitHub are trademarks of their respective owners.</sub>
