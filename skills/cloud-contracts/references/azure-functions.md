# Azure Functions Runtime & Identity-Based Connection Contracts

## Problem Addressed
Azure Functions deploy cleanly and even show `Running` in the Azure Portal while **zero triggers fire** (or host startup loops silently) because of broken `host.json` settings, missing identity-based `AzureWebJobsStorage__accountName` RBAC roles, v3 vs. v4 programming model mismatches, or plan timeout/networking mismatches.

## Files & Evidence to Inspect
- **Host & runtime config**: `host.json`, `local.settings.json` (never deployed to Azure — check IaC!), `package.json` (`main` entry point for Node v4 model), `function_app.py` (Python v2 model), `Program.cs` (.NET isolated worker)
- **IaC (`*.bicep`, `*.tf`)**: `Microsoft.Web/sites` (`kind: 'functionapp,linux'`), `siteConfig.appSettings`, `Microsoft.Authorization/roleAssignments` on the backing Storage Account and Service Bus / Event Hubs namespaces
- **Function trigger declarations**: Queue/Topic/Blob/Timer/HTTP trigger connection names (`connection: 'ServiceBusConnection'` -> must match `ServiceBusConnection__fullyQualifiedNamespace` for identity-based connections!)

## High-Value Verification Checks
1. **Identity-based `AzureWebJobsStorage` contract** (Verified against Microsoft Learn 2026-11-28):
   - When replacing `AzureWebJobsStorage` connection string with Managed Identity:
     - **System-Assigned MI** requires `AzureWebJobsStorage__accountName`.
     - **User-Assigned MI** requires ALL THREE: `AzureWebJobsStorage__accountName`, `AzureWebJobsStorage__clientId`, and `AzureWebJobsStorage__credential = managedidentity`.
   - Required Storage Account RBAC roles on the host identity:
     - `Storage Blob Data Owner` (`b7e6dc6d-f1e8-4753-8033-0f276bb0955b`) — required for host leases/containers.
     - `Storage Table Data Contributor` (`7ee386e9-84f0-448e-80a6-f185f6533131`) — required for host diagnostics/state.
     - `Storage Queue Data Contributor` (`974c5e8b-45b9-4653-ba55-5f855dd0fb88`) — required for Queue triggers/outputs & internal host queues.
2. **Identity-based Service Bus / Event Hubs triggers**:
   - A trigger referencing `connection: 'OrdersBus'` MUST have `OrdersBus__fullyQualifiedNamespace` (e.g., `sb-prod.servicebus.windows.net`) — NOT a raw URL with `https://` — plus `Azure Service Bus Data Receiver` (`4f6d3b9b-027b-4f4c-9142-0e5a2a2247e0`) or `Azure Event Hubs Data Receiver`.
3. **Node v4 / Python v2 / .NET Isolated worker mismatch**:
   - .NET Isolated requires `FUNCTIONS_WORKER_RUNTIME = dotnet-isolated` (setting `dotnet` breaks startup!).
   - Node v4 requires `"main": "dist/src/functions/*.js"` (or barrel file) in `package.json` AND `AzureWebJobsFeatureFlags` not blocking indexing.
4. **Consumption plan timeout trap**:
   - `host.json` `functionTimeout` exceeding `00:10:00` on Consumption plan fails or gets capped (Flex Consumption / Premium / Dedicated required for long-running AI/RAG ingestion functions).

## Common False Positives
- `local.settings.json` missing from Git is **good security hygiene** (it should be `.gitignore`d); check Bicep/Terraform `appSettings` instead, never flag missing `local.settings.json` as a defect.
- Azure Functions v4 Node/Python v2 code-first models do not have per-function `function.json` files — do not flag missing `function.json`.

## Remediation & Verification
Align `FUNCTIONS_WORKER_RUNTIME`, `*_fullyQualifiedNamespace` / `__accountName` naming, and Storage/Service Bus data-plane role assignments in Bicep/Terraform. Validate with `func start` locally (when authorized) and `scripts/compare_contracts.py`.
