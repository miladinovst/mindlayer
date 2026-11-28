# MindLayer Architecture

MindLayer is an open-source **engineering intelligence layer** delivered exclusively as portable [Agent Skills](https://agentskills.io/specification), JSON Schemas, compact domain references, and zero-dependency Python 3 deterministic scripts.

There is no hosted backend, no custom LLM API key, no mandatory MCP server, and no custom agent runtime. The host AI coding agent supplies semantic reasoning; MindLayer supplies structured protocols, evidence discipline, and deterministic verification.

---

## Architectural Layers

```mermaid
flowchart TB
    User["Developer Prompt / Git Diff / PR"] --> Host["Host AI Coding Agent\n(Claude Code, Cursor, Copilot, Codex, Gemini CLI, OpenCode, Windsurf)"]
    Host --> Router["Flagship Orchestrator\nskills/change-review"]
    Router --> Skills["11 Specialized Skills\nblast-radius | cloud-contracts | identity-trace | tenant-isolation\nai-regression | implementation-proof | deployment-proof | cost-impact\nincident-replay | rollback-plan | system-memory"]
    Skills --> Refs["Progressive-Disclosure References\nskills/*/references/*.md"]
    Skills --> Scripts["Deterministic Python 3 Scripts\n(stdlib-only, read-only, path-safe)"]
    Skills --> ETG["Engineering Truth Graph (ETG)\nJSON / JSONL + .mindlayer/"]
    Scripts --> Evidence["Unified Engineering Evidence Protocol\nVERIFIED | INFERRED | UNVERIFIED | CONTRADICTED"]
    ETG --> Evidence
    Evidence --> Report["Structured Finding & Release Assessment"]
```

---

## The 8-Step Core Engineering Workflow

Every MindLayer skill enforces the same disciplined reasoning loop:

1. **Discover** — Inspect the real repository: languages, frameworks, lockfiles/SDK versions, services, IaC, CI/CD pipelines, configuration files, tests, and docs.
2. **Understand** — Pin down the exact comparison scope (commit, diff, PR, branch, or design proposal) and system boundaries without inventing unobserved architecture.
3. **Map** — Construct or load a fresh partial Engineering Truth Graph (`.mindlayer/` when present) linking code, infrastructure, data stores, identities, AI models, and invariants.
4. **Investigate** — Load *only* the relevant reference files (progressive disclosure) and trace cross-layer contracts and data/auth flows.
5. **Verify** — Confirm hypotheses using deterministic scripts, source files, installed SDK definitions, tests, official docs, or authorized runtime exports.
6. **Challenge** — Actively attempt to **disprove** every candidate finding: search for middleware, compensating controls, conditional guards, defaults, or environment overrides.
7. **Report** — Emit concise, actionable findings ranked by operational impact, strictly separating `VERIFIED` defects from `INFERRED`/`UNVERIFIED` risks and disclosing unknowns.
8. **Revalidate** — Only when authorized to modify code: apply the minimal safe fix, run targeted verification tests, compare before/after evidence, and update findings honestly.

---

## Multi-Cloud Extensibility Without Redesign

MindLayer ships with deep initial specialization in the **Microsoft & Azure ecosystem** (Azure compute/data/AI/integration, Microsoft Entra ID, Microsoft Graph, Microsoft 365, GitHub Actions, Azure DevOps, Bicep/Terraform).

Expanding to **AWS, GCP, or Kubernetes** requires zero schema or workflow changes:

1. **ETG Schema**: Every node carries an `ecosystem` field (`azure`, `microsoft-365`, `github`, `aws`, `gcp`, `kubernetes`, `generic`) and generic structural `kind` values (`infrastructure-resource`, `managed-identity`, `message-queue`, `vector-index`).
2. **Evidence & Finding Schemas**: Cloud-agnostic locators, observations, and finding categories (`configuration-mismatch`, `missing-data-plane-role`, `missing-tenant-filter`).
3. **Skill Modularity**: Adding AWS IAM or GCP Workload Identity support means adding focused reference modules (e.g., `references/aws-iam.md`) and optional extractor rules inside the relevant skill without touching the core orchestration or evidence protocol.

---

## Self-Containment Guarantee

Each directory under `skills/<skill-name>/` is a standalone, independently installable unit:
- No relative links escape `skills/<skill-name>/`.
- Every skill includes its own `SKILL.md`, focused `references/`, report template in `assets/`, and optional stdlib-only `scripts/`.
- Verified automatically on every push by `python scripts/build_skill_packages.py --verify`.
