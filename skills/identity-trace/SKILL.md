---
name: identity-trace
description: Traces end-to-end authentication and authorization chains across Microsoft Entra ID, OAuth 2.0, OIDC, Managed Identities, App Registrations, On-Behalf-Of (OBO) flows, Microsoft Graph, and Azure data-plane RBAC. Use when debugging 401/403 failures, reviewing identity/RBAC changes, or verifying token audiences and permissions before deployment.
license: MIT
metadata:
  author: mindlayer
  version: "0.1.0"
---

# Identity Trace

**Mission**: Map every hop in an authentication and authorization chain (e.g., `User -> Frontend -> Backend API -> Managed Identity -> Azure AI Search`) and pinpoint the exact failure class — distinguishing authentication failure from data-plane authorization failure, audience mismatch, tenant mismatch, missing consent, or network misdiagnosis.

> **Zero-Secret Rule**: Never request or print raw production access tokens, refresh tokens, passwords, or client secrets. Inspect only redacted claim structures (`aud`, `iss`, `tid`, `scp`, `roles`, `azp`) and repository/IaC definitions.

## When to Activate

- Asked to "trace authentication from our frontend to Azure AI Search / Cosmos DB / Microsoft Graph"
- Debugging `401 Unauthorized`, `403 Forbidden`, `AADSTS*` errors, OBO token exchange failures, or Managed Identity failures
- Reviewing changes to MSAL, `Microsoft.Identity.Web`, `DefaultAzureCredential`, App Registration manifests, or Azure `roleAssignments`

## When NOT to Activate

- Pure UI/styling, local algorithms, or unauthenticated public static assets with no Entra ID, OAuth, Managed Identity, or RBAC boundary

---

## Core 8-Step Protocol

### 1. Discover
Inventory every identity actor and credential mechanism in the codebase:
- Frontend auth config (MSAL `authority`, `clientId`, `scopes`, redirect URIs)
- Backend token validation (`audience`, `issuer`, `tenantId`, required `scp` / `roles`)
- Downstream identity calls (`DefaultAzureCredential`, `ManagedIdentityCredential`, `OnBehalfOfCredential`, `ClientSecretCredential`, Graph SDK)
- IaC identity & RBAC definitions (`identity: { type: 'SystemAssigned' | 'UserAssigned' }`, `Microsoft.Authorization/roleAssignments`, `Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments`, `disableLocalAuth`)

### 2. Understand
Identify the exact caller-to-target chain and confirm whether each hop uses **delegated** permissions (user context / OBO), **application** permissions (daemon / app-only), or **Managed Identity** (Azure RBAC).

### 3. Map
Construct the hop-by-hop chain:
`Principal -> Token Issuer (Entra ID) -> Audience / Scope -> Downstream Service -> Control vs. Data-Plane RBAC -> Network Boundary`

### 4. Investigate (Progressive Disclosure)
Read **only** the relevant reference guides:
- Entra ID, OAuth 2.0, OBO & Microsoft Graph failure modes → [references/entra-and-graph-flows.md](references/entra-and-graph-flows.md)
- Microsoft Graph, SharePoint `Sites.Selected` & Teams SSO → [references/microsoft-graph-and-m365.md](references/microsoft-graph-and-m365.md)
- Managed Identity, Azure data-plane RBAC & network confusion → [references/managed-identity-and-rbac.md](references/managed-identity-and-rbac.md)
- Key Vault RBAC/Access Policy, ACR `AcrPull` & AKS Workload Identity → [references/key-vault-and-workload-identity.md](references/key-vault-and-workload-identity.md)
- Official verified Microsoft sources → [references/official-sources.md](references/official-sources.md)

### 5. Verify
Run the deterministic identity & RBAC tracer when Python 3 is available:

```bash
python scripts/trace_identity.py <target-dir>
python scripts/trace_identity.py <target-dir> --json
```

Distinguish explicitly among the 9 failure classes:
1. Authentication failure (cannot acquire token)
2. Authorization failure (token valid, missing role/permission)
3. Incorrect token audience (`aud` mismatch)
4. Tenant mismatch (`tid` / single-tenant vs multi-tenant `iss`)
5. Missing admin/user consent (`AADSTS65001`)
6. Missing app roles (`roles` claim absent)
7. Missing **data-plane** RBAC role (has control-plane `Contributor` or `Search Service Contributor` instead of `Search Index Data Reader`, etc.)
8. Incorrect identity selection (multiple user-assigned identities without `AZURE_CLIENT_ID`)
9. Network/Private Endpoint/firewall block misdiagnosed as 403 identity failure (`AuthorizationFailure` vs `IpAuthorizationFailure`)

### 6. Challenge (False-Positive Prevention)
- Check whether role assignments live in an external landing-zone repo (if zero `roleAssignments` appear in this repo, mark missing RBAC as `UNVERIFIED`, not `VERIFIED`).
- Check whether Key Vault uses legacy Access Policies (`enableRbacAuthorization: false`) instead of Azure RBAC.
- Check whether `api://<client-id>` vs `<client-id>` audience normalization applies in v1 vs v2 Entra tokens.

### 7. Report
Use [assets/identity-trace-report.md](assets/identity-trace-report.md). Include the hop-by-hop ASCII/Mermaid chain, exact failure hop, verified evidence on both code and IaC sides, and safe redacted verification steps.

### 8. Revalidate
When authorized to fix: assign the least-privilege data-plane role or fix the audience/clientId/OBO configuration, re-run `scripts/trace_identity.py`, and verify with redacted claim inspection or authorized integration tests.
