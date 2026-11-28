# Azure Developer CLI (`azd`), GitHub Actions & Azure DevOps Contracts

## Problem Addressed
Infrastructure provisions cleanly and code builds cleanly, yet `azd deploy`, GitHub Actions, or Azure DevOps pipelines deploy the wrong service, target the wrong container image, fail OIDC token exchange, or silently drop environment variables between `infra/` outputs and app deploys.

## Files & Evidence to Inspect
- **Azure Developer CLI (`azd`)**:
  - `azure.yaml` -> `services.<serviceKey>` (`host`, `project`, `language`, `dist`)
  - `infra/**/*.bicep` -> resource tag `'azd-service-name': '<serviceKey>'` (MUST match `azure.yaml` service key character-for-character, or `azd deploy` cannot find the target Azure resource!)
  - `infra/main.bicep` `output` names consumed by `.azure/<env>/.env` or `azd` hooks (`predeploy`/`postprovision`)
- **GitHub Actions (`.github/workflows/*.yml`)**:
  - OIDC Federated Identity: requires `permissions: id-token: write` alongside `azure/login@v2` with `client-id`, `tenant-id`, `subscription-id` (no expiring client secret needed)
  - Deploy action parameters: `azure/container-apps-deploy-action`, `azure/webapps-deploy`, `azure/functions-action` (`app-name`, `package`, `targetPort`, `environmentVariables`)
- **Azure DevOps (`azure-pipelines*.yml`)**:
  - `AzureCLI@2` / `AzureWebApp@1` / `AzureContainerApps@1` task `azureSubscription` service connection name (prefer Workload Identity Federation over expiring SP secrets)
  - Variable group references (`- group: ...`) and macro syntax (`$(VAR_NAME)`) vs Bicep parameter names

## Verification Strategy
1. Match every `services.<key>` in `azure.yaml` to an exact `'azd-service-name': '<key>'` tag on a compute resource in `infra/**/*.bicep`.
2. Match every Bicep `output` consumed by CI/CD steps or `azd` hooks (case-sensitive in GitHub Actions `steps.<id>.outputs.*`).
3. Verify GitHub Actions workflows using `azure/login@v2` without `creds:` explicitly grant `permissions: id-token: write`.
4. Verify Container Apps image push/pull contracts: if workflow pushes to Azure Container Registry (ACR), verify the Container App's Managed Identity holds `AcrPull` (`7f951dda-4ed3-4680-a7ca-43fe172d538d`) on that ACR!

## Common False Positives
- Missing secret values in `.github/workflows/*.yml` referencing `${{ secrets.AZURE_CLIENT_ID }}` are expected — mark secret existence in GitHub Environment as `UNVERIFIED (external CI config)`, never a confirmed defect.
- `azd` hooks running cross-platform scripts (`posix` + `windows`) may look duplicated; inspect both before flagging.
