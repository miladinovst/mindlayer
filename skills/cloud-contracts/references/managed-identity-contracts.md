# Managed Identity & Data-Plane RBAC Contracts

## Problem Addressed
Modern Azure applications use `DefaultAzureCredential` / `ManagedIdentityCredential` instead of API keys. A service acquires a valid Entra ID token, yet fails with HTTP `403 Forbidden` because IaC granted a **control-plane** role (like `Contributor` or `Search Service Contributor`) instead of the required **data-plane** role, or missed a role assignment entirely.

## Verified Azure Built-In Data-Plane Role GUIDs (Checked 2026-11-28)
| Azure Service | Code Operation | Required Data-Plane Role | Role Definition GUID |
| :--- | :--- | :--- | :--- |
| Azure AI Search | Query / vector search | `Search Index Data Reader` | `1407120a-92aa-4202-b7e9-c0e197c71c8f` |
| Azure AI Search | Upload / merge / delete docs | `Search Index Data Contributor` | `8ebe5a00-799e-43f5-93ac-243d3dce84a7` |
| Azure OpenAI / Foundry | Chat / embeddings inference | `Cognitive Services OpenAI User` | `5e0bd9bd-7b93-4f28-af87-19fc36ad61bd` |
| Azure Key Vault (RBAC) | Read secret values | `Key Vault Secrets User` | `4633458b-17de-408a-b874-0445c86b69e6` |
| Azure Service Bus | Send messages | `Azure Service Bus Data Sender` | `69a216fc-b8fb-44d8-bc22-1f3c2cd27a39` |
| Azure Service Bus | Receive / complete messages | `Azure Service Bus Data Receiver` | `4f6d3b9b-027b-4f4c-9142-0e5a2a2247e0` |
| Azure Storage Blob | Read / write blobs | `Storage Blob Data Contributor` | `ba92f5b4-2d11-453d-a403-e96b0029c9fe` |
| Azure Cosmos DB (SQL) | Read / write items (native SQL RBAC) | `Cosmos DB Built-in Data Contributor` | `00000000-0000-0000-0000-000000000002` |
| Azure Cosmos DB (SQL) | Read items only (native SQL RBAC) | `Cosmos DB Built-in Data Reader` | `00000000-0000-0000-0000-000000000001` |

## Verification Strategy
1. Identify every Azure SDK client initialized with `DefaultAzureCredential` or `ManagedIdentityCredential`.
2. Check IaC (`Microsoft.Authorization/roleAssignments` or `Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments`) targeting the workload's `principalId`.
3. Verify the GUID matches the required **data-plane** role, and check if `disableLocalAuth: true` is set while code still expects an API key (or vice versa).

## Common False Positives
- Role assignments managed in a separate platform/landing-zone repository (if no `roleAssignments` exist anywhere in the repo, classify as `UNVERIFIED` rather than `VERIFIED` missing role, unless the repo explicitly manages other RBAC roles for the same workload).
- Key Vault using legacy Access Policies (`enableRbacAuthorization: false`) rather than Azure RBAC.

## Microsoft-Specific Constraints
- **Cosmos DB SQL data-plane RBAC** uses `Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments`, NOT standard `Microsoft.Authorization/roleAssignments`. Assigning `DocumentDB Account Contributor` does NOT grant item read/write access.
- **User-assigned managed identity**: Code using `DefaultAzureCredential` must pass `managedIdentityClientId` (or set `AZURE_CLIENT_ID`), otherwise IMDS may fail when multiple identities are attached.
