# Changelog

All notable changes to **MindLayer** are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-11-28

### Added
- **Engineering Truth Graph (ETG)** portable JSON/JSONL specification (`schemas/graph.schema.json`) and deterministic CLI (`scripts/etg.py`) supporting direct/indirect/reverse traversal, cycle detection, transitive blast radius, stale-evidence detection, and before/after diffs.
- **Unified Engineering Evidence Protocol** (`schemas/evidence.schema.json`, `schemas/finding.schema.json`, `schemas/report.schema.json`) separating severity from verification status (`VERIFIED`, `INFERRED`, `UNVERIFIED`, `CONTRADICTED`, `NOT_APPLICABLE`).
- **12 independently installable Agent Skills** compliant with the [agentskills.io](https://agentskills.io/specification) open standard with **50 focused Microsoft & Azure engineering references** covering Azure AI / Foundry, Entra ID / OBO / Microsoft Graph, SharePoint ACL trimming, Azure Functions identity storage, Container Apps, APIM & Private Endpoints, `azd` / GitHub Actions / Azure DevOps, Cosmos DB, Service Bus, Key Vault, ACR `AcrPull`, AKS Workload Identity, and Power Platform:
  - `change-review` (flagship orchestrator)
  - `blast-radius`
  - `cloud-contracts`
  - `identity-trace`
  - `tenant-isolation`
  - `ai-regression`
  - `implementation-proof`
  - `deployment-proof`
  - `cost-impact`
  - `incident-replay`
  - `rollback-plan`
  - `system-memory`
- **Brand & architecture visuals** (`assets/mindlayer-banner.jpg`, `assets/mindlayer-icon.jpg`, `assets/mindlayer-azure-architecture.jpg`).
- **7 runnable synthetic demonstration scenarios** (Demos A–G) across 4 Microsoft/Azure reference architectures.
- **MindLayer Bench** (`evals/`) with 56 structured evaluation cases spanning activation, correctness, false-positive traps, cross-layer defects, and adversarial prompt-injection defenses.
- **Deterministic validation & packaging toolchain** (`scripts/validate_skills.py`, `scripts/validate_schemas.py`, `scripts/generate_catalog.py`, `scripts/build_skill_packages.py`) and CI workflow (`.github/workflows/validate.yml`).
