# Demo F: The Identity Failure (Synthetic Example)

> **Synthetic Demonstration**: Synthetic Microsoft Entra ID / Managed Identity scenario created for MindLayer testing, not a real customer incident.

## Scenario
An Azure application authenticates with `DefaultAzureCredential` (Managed Identity) to query Azure AI Search. Token acquisition succeeds, yet data-plane queries return HTTP `403 Forbidden` because `infra/rbac.bicep` assigned the **control-plane** role `Search Service Contributor` (`7ca78c08-252a-4471-8644-bb5ff32d4ba0`) instead of the **data-plane** role `Search Index Data Reader` (`1407120a-92aa-4202-b7e9-c0e197c71c8f`).

## Run Deterministically
```bash
python skills/identity-trace/scripts/trace_identity.py examples/microsoft-graph-app/demo-f-identity-failure/after
python skills/identity-trace/scripts/trace_identity.py examples/microsoft-graph-app/demo-f-identity-failure/fixed
python -m unittest examples/microsoft-graph-app/demo-f-identity-failure/regression_test.py
```
