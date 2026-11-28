# Key Vault, ACR Pull & AKS Workload Identity Contracts

## Problem Addressed
Even after Managed Identity works for Storage or Search, deployments stall on three classic Azure infrastructure identity traps: Key Vault `@Microsoft.KeyVault(...)` syntax/RBAC mismatches, Azure Container Registry `AcrPull` missing on Container Apps/AKS, and AKS OIDC Workload Identity federated credential mismatches.

## Verified High-Frequency Failure Modes (Checked 2026-11-28)
1. **Azure Container Registry `AcrPull` missing during revision startup**:
   - Container Apps (`registries: [{ server: acr.properties.loginServer, identity: uami.id }]`) and AKS kubelet identities MUST hold **`AcrPull`** (`7f951dda-4ed3-4680-a7ca-43fe172d538d`) on the ACR resource.
   - **Ordering trap**: In Bicep, if the Container App deploys *in parallel* with the `AcrPull` role assignment (missing `dependsOn` or module ordering), the first revision fails with `MANIFEST_UNKNOWN` / `UNAUTHORIZED` before RBAC propagates!
2. **Key Vault RBAC vs. legacy Access Policy mismatch**:
   - When `enableRbacAuthorization: true` is set on `Microsoft.KeyVault/vaults`, legacy `accessPolicies` are ignored — the workload identity MUST have **`Key Vault Secrets User`** (`4633458b-17de-408a-b874-0445c86b69e6`).
   - Conversely, when `enableRbacAuthorization: false`, Azure RBAC `Key Vault Secrets User` does nothing — an Access Policy (`secrets: ['get']`) is required!
3. **App Service / Functions Key Vault reference syntax**:
   - Versionless references (`@Microsoft.KeyVault(VaultName=myvault;SecretName=mysecret)` or `SecretUri=https://myvault.vault.azure.net/secrets/mysecret/`) auto-rotate; pinning a secret version breaks silently when rotated unless updated.
   - User-assigned MI Key Vault references on App Service require setting `keyVaultReferenceIdentity` on the site resource (otherwise App Service attempts to use System-Assigned MI and fails!).
4. **AKS Workload Identity federated credential mismatch**:
   - Every one of four fields must match exactly:
     1. K8s ServiceAccount annotation `azure.workload.identity/client-id: <uami-client-id>`
     2. Pod label `azure.workload.identity/use: "true"`
     3. Federated identity `issuer` == exact AKS OIDC issuer URL
     4. Federated identity `subject` == `system:serviceaccount:<namespace>:<service-account-name>` (case-sensitive!)

## Remediation & Verification
Check `enableRbacAuthorization` mode on every Key Vault, enforce `dependsOn` after `AcrPull` role assignment for Container Apps, verify `keyVaultReferenceIdentity` when using UAMI on App Service, and cross-check all 4 AKS Workload Identity fields.
