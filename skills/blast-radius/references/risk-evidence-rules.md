# Evidence-Based Risk Assessment Rules

## Problem Addressed
Arbitrary AI-generated risk scores ("82% chance of outage") create false precision and erode engineering trust.

## Rules for Risk Classification
Classify overall change impact strictly from explicit, verifiable factors:

| Level | Criteria (Must Cite Evidence) |
| :--- | :--- |
| **Critical** | Verified breaking change to a production data contract, security/tenant boundary, irreversible schema drop with active consumer, or shared identity/ingress route. |
| **High** | Verified breaking contract between services/infra, broken required env var, or unverified change touching multi-service core paths with zero test coverage. |
| **Medium** | Behavioral change affecting internal callers with partial test coverage, or additive contract change requiring coordinated deployment order. |
| **Low** | Localized change with verified isolated scope and passing targeted tests. |

## Required Uncertainty Disclosure
Always list:
1. **What was verified** (exact files, graph edges, tests).
2. **What could NOT be verified** (external repos, Power Platform flows, live APIM policies, dynamic runtime subscribers).
3. **Smallest verification action** that resolves each uncertainty (e.g., "Query Application Insights dependencies for `/api/v1/documents` callers over the last 30 days").
