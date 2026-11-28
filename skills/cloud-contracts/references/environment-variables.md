# Environment Variable & App Settings Contracts

## Problem Addressed
Applications read configuration names at runtime (`process.env.AZURE_SEARCH_ENDPOINT`, `os.environ["COSMOS_ENDPOINT"]`, `config["Search:Endpoint"]`), while IaC and CI/CD inject them under a different name (`SEARCH_ENDPOINT`), wrong nesting separator, or omit them for a target deployment environment. Builds and mocked unit tests still pass.

## Files & Evidence to Inspect
- **TypeScript / JavaScript**: `process.env.VAR`, `process.env["VAR"]`, `import.meta.env.*`, Zod/Joi env schemas (`src/config.*`, `src/env.*`).
- **Python**: `os.environ["VAR"]`, `os.getenv("VAR")`, Pydantic `BaseSettings` (`env_prefix`, `AliasChoices`).
- **C# / .NET**: `Environment.GetEnvironmentVariable("VAR")`, `IConfiguration["Section:Key"]` (remember Azure Linux App Service / Container Apps maps `:` to `__` double underscore!).
- **IaC & CI/CD**:
  - Bicep: `properties.configuration.secrets`, `properties.template.containers[].env[]`, `properties.siteConfig.appSettings[]`
  - Terraform: `azurerm_linux_web_app.app_settings`, `azurerm_container_app.template.container.env`
  - GitHub Actions: `env:`, `azure/webapps-deploy`, `azure/container-apps-deploy-action`
  - Docker / Compose / K8s: `ENV`, `environment:`, `ConfigMap`, `Secret`

## Verification Strategy
1. Extract every consumer env key with file + line number and determine whether it is **required** (throws/crashes when missing) or **optional** (has default/fallback).
2. Extract every provider-supplied env key across Bicep, Terraform, ARM, Compose, K8s, and CI/CD deployment jobs.
3. Cross-match exact names (case-sensitive on Linux containers!). Flag near-matches (e.g., `AZURE_SEARCH_ENDPOINT` vs `SEARCH_ENDPOINT`) with high confidence.

## Common False Positives
- **Azure platform-injected variables**: `PORT`, `WEBSITE_SITE_NAME`, `WEBSITE_HOSTNAME`, `IDENTITY_ENDPOINT`, `IDENTITY_HEADER`, `MSI_ENDPOINT`, `FUNCTIONS_WORKER_RUNTIME`, `AZURE_CLIENT_ID` (sometimes set via managed identity block).
- **Local-only dev variables**: `NODE_ENV`, `DEBUG`, `LOG_LEVEL`, `DOTNET_ENVIRONMENT` when safe defaults exist.
- **.NET hierarchical mapping**: `OpenAI:Endpoint` in C# matches `OpenAI__Endpoint` in Linux environment variables — do NOT flag `:` vs `__` as a mismatch on Linux containers.
- **External secret stores**: Azure App Configuration or Key Vault references (`@Microsoft.KeyVault(SecretUri=...)`) may supply variables outside Bicep; if App Configuration is referenced in startup code, classify missing IaC vars as `UNVERIFIED` rather than `VERIFIED`.

## Microsoft-Specific Constraints
- Azure Container Apps & Linux App Service environment variable names are **case-sensitive**.
- Azure Key Vault secret names cannot contain underscores (`_`); hyphens (`-`) are mapped to `--` in .NET Key Vault configuration provider.
- Container Apps `secretRef` entries must match a secret declared in `configuration.secrets[].name` in the same Container App resource.

## Remediation & Re-verification
Align the exact variable name on either consumer or provider side (prefer aligning IaC to canonical SDK/app naming unless live environments already rely on the existing name, in which case migrate compatibly). Re-run `scripts/compare_contracts.py` and execute a startup config-validation test.
