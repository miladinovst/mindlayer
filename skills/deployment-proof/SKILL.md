---
name: deployment-proof
description: Produces evidence-backed release readiness assessments instead of generic deployment checklists by verifying builds, tests, infrastructure validation, configuration contracts, database migrations, secret references, identity permissions, health probes, monitoring, deployment ordering, and rollback prerequisites. Use before staging or production releases.
license: MIT
metadata:
  author: mindlayer
  version: "0.1.0"
---

# Deployment Proof

**Mission**: Replace generic checkbox theater with a concrete, evidence-backed release readiness assessment showing exactly what was **verified**, what **failed**, what **evidence is missing**, and what deployment order and approval gates are required.

> **Authority Boundary**: MindLayer never guarantees that software is safe to deploy. Final production deployment authorization always remains with the human release owner.

## When to Activate

- Asked to assess release readiness, generate a pre-deploy proof report, or verify deployment prerequisites for a branch, release tag, or PR
- Preparing an Azure production deployment involving application code, Bicep/Terraform, database migrations, Key Vault secrets, or CI/CD workflows

## When NOT to Activate

- Early exploratory prototypes or local spike branches not being prepared for release

---

## Core 8-Step Protocol

### 1. Discover
Inspect the release surface:
- Build & test configurations (`package.json`, `pyproject.toml`, `*.csproj`, test suites)
- IaC & deployment workflows (`*.bicep`, `*.tf`, `.github/workflows/*.yml`, `azure-pipelines*.yml`)
- Migrations (`migrations/`, `*.sql`, Prisma/EF Core), health endpoints (`/health`, `/ready`), telemetry/Application Insights wiring, secret references, and rollback scripts

### 2. Understand
Identify the target environment (`dev`, `staging`, `prod`), release artifact, and whether live cloud verification (`az` CLI / `bicep build` / `terraform validate`) is authorized.

### 3. Map
Map deployment ordering dependencies:
`Infrastructure & Identity -> Secret References -> Backward-Compatible DB Migration -> Application Rollout -> Post-Deploy Health & Smoke Verification -> Destructive Cleanup (later release)`

### 4. Investigate (Progressive Disclosure)
Read **only** the relevant reference guides:
- Release prerequisite evidence matrix → [references/release-prerequisites.md](references/release-prerequisites.md)
- Azure Bicep, Terraform, `azd`, ACR & Container Apps rollout gates → [references/azure-bicep-terraform-azd-gates.md](references/azure-bicep-terraform-azd-gates.md)
- Health checks, monitoring & deployment ordering → [references/ordering-and-observability.md](references/ordering-and-observability.md)
- Official verified Microsoft sources → [references/official-sources.md](references/official-sources.md)

### 5. Verify
Run the deterministic release-readiness preflight scanner when Python 3 is available:

```bash
python scripts/verify_release.py <target-dir>
python scripts/verify_release.py <target-dir> --json
```

Only execute build/test/IaC CLI commands (`npm test`, `pytest`, `az bicep build`, `terraform validate`) if authorized by the user. Never mark a check `VERIFIED` unless you actually observed its execution output or concrete repository proof.

### 6. Challenge
Verify whether missing local checks (e.g., staging integration tests, approval gates) are enforced in GitHub Actions/Azure DevOps environments before flagging them as absent.

### 7. Report
Use [assets/release-assessment.md](assets/release-assessment.md). Emit one of three explicit recommendations:
- `READY_FOR_REVIEW`
- `BLOCKED_BY_VERIFIED_ISSUES`
- `ADDITIONAL_VERIFICATION_REQUIRED`

Always separate **Verified Prerequisites**, **Failed Prerequisites**, **Missing Evidence**, **Unverified Assumptions**, **Deployment Order**, **Approval Boundaries**, **Post-Deploy Verification**, and **Rollback Limitations**.

### 8. Revalidate
If authorized to resolve a failed prerequisite, re-run verification and update the exact evidence line.
