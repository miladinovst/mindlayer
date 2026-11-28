# Demo B: The Enterprise Data Leak (Synthetic Example)

> **Synthetic Demonstration**: Synthetic multi-tenant RAG scenario created for MindLayer testing, not a real customer incident.

## Scenario
A multi-tenant RAG service updates its Azure AI Search retrieval function to add semantic ranking. JWT authentication still works and documents return cleanly, **but the `filter: "tenantId eq '...'"` option was accidentally dropped**, exposing other customers' private documents in LLM answers.

## Run Deterministically
```bash
python skills/tenant-isolation/scripts/audit_tenant_isolation.py examples/multitenant-saas/demo-b-enterprise-data-leak/after
python skills/tenant-isolation/scripts/audit_tenant_isolation.py examples/multitenant-saas/demo-b-enterprise-data-leak/fixed
python -m unittest examples/multitenant-saas/demo-b-enterprise-data-leak/regression_test.py
```
