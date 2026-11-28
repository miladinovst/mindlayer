# Managed Identity, Azure Data-Plane RBAC & Network Misdiagnosis

## Problem Addressed
An Azure workload (Container App, App Service, Function App, AKS pod) successfully obtains an Entra ID access token from IMDS/MSI (`token acquired`), yet the downstream Azure service rejects the request with HTTP `403 Forbidden`. Engineers waste hours debugging authentication when the real issue is **missing data-plane RBAC**, **wrong user-assigned identity**, or **IP firewall / Private Endpoint denial**.

## Control-Plane vs. Data-Plane Trap (Verified 2026-11-28)
| Target Service | Wrong Role (Control-Plane Only — Still 403 on Data!) | Required Data-Plane Role | Data-Plane Role GUID |
| :--- | :--- | :--- | :--- |
| Azure AI Search | `Contributor` / `Search Service Contributor` (`7ca78c08-252a-4471-8644-bb5ff32d4ba0`) | `Search Index Data Reader` / `Search Index Data Contributor` | `1407120a-92aa-4202-b7e9-c0e197c71c8f` / `8ebe5a00-799e-43f5-93ac-243d3dce84a7` |
| Azure Storage | `Contributor` / `Storage Account Contributor` | `Storage Blob Data Reader` / `Storage Blob Data Contributor` | `2a2b9908-6ea1-4ae2-8e65-a410df84e7d1` / `ba92f5b4-2d11-453d-a403-e96b0029c9fe` |
| Azure Key Vault (RBAC) | `Key Vault Contributor` | `Key Vault Secrets User` | `4633458b-17de-408a-b874-0445c86b69e6` |
| Azure OpenAI / Foundry | `Cognitive Services Contributor` | `Cognitive Services OpenAI User` | `5e0bd9bd-7b93-4f28-af87-19fc36ad61bd` |
| Azure Service Bus | `Azure Service Bus Data Owner` omitted; only `Contributor` granted | `Azure Service Bus Data Sender` / `Data Receiver` | `69a216fc-b8fb-44d8-bc22-1f3c2cd27a39` / `4f6d3b9b-027b-4f4c-9142-0e5a2a2247e0` |
| Azure Cosmos DB (SQL) | `DocumentDB Account Contributor` (`5bd9cd88-...`) | `Cosmos DB Built-in Data Reader` / `Contributor` (via `sqlRoleAssignments`) | `00000000-0000-0000-0000-000000000001` / `00000000-0000-0000-0000-000000000002` |

## Additional Subtle Failure Modes
1. **User-Assigned Managed Identity ambiguity**: Resource attaches `UserAssigned` identity in Bicep, but code calls `new DefaultAzureCredential()` without `managedIdentityClientId` / `AZURE_CLIENT_ID` -> IMDS returns `400` or picks wrong identity.
2. **Azure AI Search `authOptions` disabled**: Search service created with `authOptions: { apiKeyOnly: {} }` rejects all Entra ID bearer tokens even when RBAC roles are correctly assigned! Must use `aadOrApiKey` or `disableLocalAuth: true`.
3. **Network firewall masquerading as 403**: `publicNetworkAccess: 'Disabled'` or Storage/Key Vault/Search firewall blocks outbound IP -> error message mentions `AuthorizationFailure` or `Client address is not authorized`, NOT RBAC. Always inspect `publicNetworkAccess` and Private Endpoints before blaming identity.
