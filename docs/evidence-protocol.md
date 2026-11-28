# Unified Engineering Evidence Protocol

Every MindLayer skill speaks one consistent evidence and finding protocol (`schemas/evidence.schema.json`, `schemas/finding.schema.json`, `schemas/report.schema.json`).

This prevents the single most common failure mode of AI code reviews: presenting an unverified guess with the same confidence as a proven defect.

---

## Separating Severity from Verification Status

Severity measures **potential blast radius / business harm**.
Verification status measures **strength of proof**.

They are completely independent axes:

| Status | Meaning | Example |
| :--- | :--- | :--- |
| `VERIFIED` | Confirmed directly in real repository files, deterministic script output, executed tests, or authorized runtime exports. | `src/config.ts:18` reads `AZURE_SEARCH_ENDPOINT`, while `infra/app.bicep:42` only sets `SEARCH_ENDPOINT`. |
| `INFERRED` | Logically deduced from strong indirect evidence, but one link in the chain could not be directly observed. | Bicep omits a Cosmos DB data-plane role assignment, which may be granted outside the repository via Terraform or portal. |
| `UNVERIFIED` | Hypothesis worth checking, but required runtime or external evidence is unavailable locally. | Production Key Vault secret `OpenAiApiKey` existence cannot be verified offline. |
| `CONTRADICTED` | Initial hypothesis was disproved during the **Challenge** phase. | Suspected missing tenant filter was actually enforced by global ASP.NET Core query filter in `AppDbContext.cs:54`. |
| `NOT_APPLICABLE` | Check intentionally skipped because the change does not touch the relevant surface. | Azure identity trace skipped on a CSS-only change. |

**Hard Rule**: A `critical` finding with status `UNVERIFIED` must **never** be reported as a confirmed vulnerability or cause a `BLOCKED_BY_VERIFIED_ISSUES` verdict without explicit confirmation.

---

## Required Finding Fields

Every material finding (`ML-<DOMAIN>-<NNN>`) contains:

1. `id` — Stable identifier (e.g., `ML-CONTRACT-001`, `ML-TENANT-001`, `ML-ROLLBACK-001`)
2. `type` — Machine-readable category (`configuration-mismatch`, `missing-tenant-filter`, `fake-implementation`, etc.)
3. `title` — Concise, specific defect summary
4. `severity` — `critical`, `high`, `medium`, `low`, or `informational`
5. `status` — `VERIFIED`, `INFERRED`, `UNVERIFIED`, `CONTRADICTED`, or `NOT_APPLICABLE`
6. `affectedComponents` — Concrete list of impacted services, resources, or modules
7. `evidence` — One or more evidence objects with real locators (paths, line ranges, observations, method)
8. `explanation` — Precise technical mechanism
9. `operationalImpact` — Concrete failure mode if shipped unchanged
10. `remediation` — Minimal, actionable fix
11. `verification` — Exact test, script, or command to confirm the defect and verify the fix
12. `limitations` — Explicit scope boundaries (e.g., offline-only analysis, external IaC not inspected)

---

## Non-Fabrication & Redaction Rules

- **Never invent paths or line numbers**: If line numbers cannot be determined, cite the exact symbol, key, or file locator available.
- **Never emit raw secrets**: Redact tokens, keys, connection strings, and passwords (`redacted: true`) before recording any evidence.
- **Never fabricate percentages**: Risk assessments are grounded in explicit findings and verification states, never arbitrary "87% risk score" numbers.
- **Always run the Challenge step**: Before finalizing any `critical` or `high` finding, record what compensating controls were checked in `disproofChecked`.
