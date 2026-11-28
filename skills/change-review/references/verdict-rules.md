# Release Recommendation & Verdict Rules

MindLayer uses four explicit recommendations grounded strictly in finding verification status:

| Recommendation | Trigger Condition |
| :--- | :--- |
| `BLOCKED_BY_VERIFIED_ISSUES` | At least one `critical` or `high` finding has status `VERIFIED`. |
| `ADDITIONAL_VERIFICATION_REQUIRED` | Zero `VERIFIED` critical/high blockers, **but** material `INFERRED`/`UNVERIFIED` critical/high risks or missing required tests/runtime evidence remain. |
| `READY_FOR_REVIEW` | Minor/medium issues only (or verified mitigations in place) and core verification checks passed within disclosed scope. |
| `NO_ISSUES_DETECTED` | Change inspected across all applicable protocols with zero defects found (e.g., healthy reference change or trivial non-functional edit). |

## Mandatory Guardrails
- **Never** imply guaranteed production safety; always note that final deployment sign-off belongs to the release owner.
- **Never** invent arbitrary confidence percentages or composite numeric scores.
- **Never** elevate an `UNVERIFIED` hypothesis into `BLOCKED_BY_VERIFIED_ISSUES` without concrete proof.
