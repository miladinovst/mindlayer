# Release Prerequisite Evidence Matrix

## Problem Addressed
Teams routinely check off "tests pass" and "config updated" from memory while missing a Key Vault secret, an unvalidated Bicep template, a missing health probe, or a required deployment sequence.

## Mandatory Evidence Categories
| Prerequisite | What Proves `VERIFIED` | What Forces `UNVERIFIED` / `FAILED` |
| :--- | :--- | :--- |
| Build & Tests | Observed exit code 0 from build + unit/integration test run on exact commit | Tests not executed, skipped, or failing |
| IaC Validation | Observed `bicep build` / `terraform validate` / `what-if` output | Template syntax error or unvalidated live diff |
| Config & Secret Refs | Every required env var & Key Vault `secretRef` matched across code + IaC | Unmatched var or secret whose existence in target Vault is unverified |
| Database Migrations | Migration reviewed for backward compatibility + backup/rollback strategy | Destructive `DROP` without expand/contract or missing down-path disclosure |
| Identity & RBAC | Required data-plane roles verified in IaC or authorized live RBAC query | Missing data-plane role or external landing-zone RBAC not confirmed |
| Health & Telemetry | Health endpoint path matches IaC probe; Application Insights/OTel wired | Probe path 404s or telemetry disabled/unconfigured |
| Approval Boundaries | GitHub Environment / Azure DevOps approval gate configured for prod | Direct push-to-prod without manual approval or branch protection |

## Common False Positives
- Do not fail a pure library or CLI package for lacking HTTP `/health` probes — apply HTTP readiness checks only to deployable web/container/function services.
