# Demo A: The Invisible Production Outage (Synthetic Example)

> **Synthetic Demonstration**: This is a synthetic reference scenario created for MindLayer verification, not a real customer incident.

## Scenario
A TypeScript Azure RAG service refactors its configuration loader to read `AZURE_SEARCH_ENDPOINT` instead of `SEARCH_ENDPOINT`. TypeScript compiles cleanly, mocked unit tests pass, and `infra/app.bicep` validates cleanly — yet production startup fails because `infra/app.bicep` still injects `SEARCH_ENDPOINT`.

## Run Deterministically
```bash
python skills/cloud-contracts/scripts/compare_contracts.py examples/azure-rag/demo-a-invisible-outage/after
python skills/cloud-contracts/scripts/compare_contracts.py examples/azure-rag/demo-a-invisible-outage/fixed
python -m unittest examples/azure-rag/demo-a-invisible-outage/regression_test.py
```
