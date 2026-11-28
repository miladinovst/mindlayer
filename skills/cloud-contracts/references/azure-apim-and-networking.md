# Azure API Management (APIM), Private Endpoints & Networking Contracts

## Problem Addressed
Code and RBAC roles are completely valid, yet production calls fail with `403 IpAuthorizationFailure`, `502 Bad Gateway`, DNS resolution to public IPs instead of `10.x.x.x`, or stripped auth headers because networking and API Management contracts drifted from application assumptions.

## Files & Evidence to Inspect
- **APIM policies (`*.xml`, Bicep `Microsoft.ApiManagement/service/apis/policies`)**:
  - `<set-backend-service base-url="..." />` or `backend-id`
  - `<authentication-managed-identity resource="..." />` (verify exact resource URI, e.g., `https://cognitiveservices.azure.com` for Azure OpenAI/Foundry, `https://search.windows.net` for AI Search!)
  - `<validate-jwt>` (`openid-config`, `audiences`, `required-claims`)
  - `<rewrite-uri>` stripping or altering route prefixes expected by Express/FastAPI/ASP.NET controllers
  - `<set-header name="Ocp-Apim-Subscription-Key" exists-action="delete" />` vs downstream expectations
- **Private Endpoints & VNet Bicep/Terraform**:
  - `publicNetworkAccess: 'Disabled'` on Key Vault, Storage, Cosmos DB, Azure OpenAI, Azure AI Search, or SQL Server
  - Presence of corresponding `Microsoft.Network/privateEndpoints` + `Microsoft.Network/privateDnsZones` + VNet link
  - App Service / Function App `virtualNetworkSubnetId` + `vnetRouteAllEnabled: true` (without `vnetRouteAllEnabled: true`, outbound traffic to Private Endpoints can still bypass the VNet!)
  - Container Apps Environment `vnetConfiguration.infrastructureSubnetId` (subnet size and delegation)

## Critical Microsoft Private DNS Zone Contracts
| Azure Service | Required Private DNS Zone |
| :--- | :--- |
| Azure Key Vault | `privatelink.vaultcore.azure.net` |
| Azure AI Search | `privatelink.search.windows.net` |
| Azure OpenAI / Foundry | `privatelink.openai.azure.com` / `privatelink.cognitiveservices.azure.com` |
| Azure Cosmos DB (SQL) | `privatelink.documents.azure.com` |
| Azure Storage Blob | `privatelink.blob.core.windows.net` |
| Azure Service Bus | `privatelink.servicebus.windows.net` |
| Azure SQL Database | `privatelink.database.windows.net` |

## Common False Positives
- `publicNetworkAccess: 'Disabled'` is **valid and recommended** when Private Endpoints, Private DNS Zones, and VNet integration are provisioned in a sibling platform/landing-zone repository. If the app repo does not own VNet resources, classify missing Private Endpoint definitions as `UNVERIFIED (check landing-zone IaC)`, not a confirmed defect.
- APIM Developer/Consumption tiers have different VNet capabilities than Premium/Standard v2 — verify `sku.name` before assuming VNet injection is supported.

## Remediation & Verification
Match APIM `<rewrite-uri>` paths to backend routes, verify `<authentication-managed-identity resource="...">` targets the exact Azure audience URI, and confirm `vnetRouteAllEnabled: true` whenever calling `publicNetworkAccess: 'Disabled'` PaaS services.
