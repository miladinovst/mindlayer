# Azure Bicep, Terraform & `azd` Pre-Deployment Verification Gates

## Problem Addressed
A green application build (`npm run build` / `dotnet build`) proves nothing about whether Azure Resource Manager (ARM) will accept the Bicep/Terraform deployment or whether a new Container Apps / App Service revision will actually pass readiness probes and pull its container image.

## Evidence-Backed Azure Pre-Deploy Gates (Run Only When Authorized)
| Gate | Command | What It Verifies |
| :--- | :--- | :--- |
| Bicep compile & lint | `az bicep build --file infra/main.bicep` | Syntax, API versions, linter warnings (`bicepconfig.json`) |
| ARM deployment diff | `az deployment group what-if --resource-group <rg> --template-file infra/main.bicep` | Destructive resource replacements, accidental deletes, property drift |
| Azure Developer CLI preview | `azd provision --preview` | End-to-end `azure.yaml` + Bicep parameter & tag alignment |
| Terraform plan | `terraform validate && terraform plan -out=tfplan` | Detects `forces replacement` (`-/+`) on stateful databases/storage/search |
| Container image & ACR pull | Confirm image tag exists in ACR + workload MI holds `AcrPull` (`7f951dda-4ed3-4680-a7ca-43fe172d538d`) | Prevents `ImagePullBackOff` / Container Apps revision activation failure |
| RBAC propagation order | Confirm `roleAssignments` deploy *before* revision startup or smoke test retries during propagation | Prevents transient 403s immediately after first deploy |

## Container Apps & App Service Safe Rollout Checklist
- **Container Apps**: Use `activeRevisionsMode: 'Multiple'` + explicit `Readiness` / `Liveness` HTTP probes matching an unauthenticated app route; split traffic (`10% -> 100%`) after verifying zero 5xx/403 spikes in Application Insights.
- **App Service**: Deploy to a `staging` slot with slot-sticky settings (`slotConfigNames`) verified before swapping to `production` (watch out for missing slot-sticky flags causing staging connection strings to swap into prod!).
- **Functions**: Verify `WEBSITE_RUN_FROM_PACKAGE` / zip-deploy package structure and confirm `AzureWebJobsStorage` identity roles before swap.
