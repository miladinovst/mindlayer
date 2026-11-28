# Azure Compute, Data, Observability & Retry Cost Drivers

## Problem Addressed
Non-AI code and IaC edits frequently trigger silent consumption spikes in serverless, database, and logging bills.

## Patterns to Inspect
1. **Cosmos DB Request Units (RUs)**:
   - Cross-partition queries (`WHERE` missing partition key) fan out across all physical partitions.
   - `SELECT *` on large documents with embedded vectors instead of projecting needed fields.
   - Raising provisioned RU/s or autoscale max RU/s in Bicep/Terraform.
2. **Azure Functions & Timer Triggers**:
   - Tightening CRON schedule (e.g., `0 */15 * * * *` -> `*/5 * * * * *` multiplies executions by 180x).
   - Queue trigger poison-message loops without dead-lettering or backoff.
3. **Container Apps / App Service / AKS**:
   - Raising `minReplicas` from `0` to `3` eliminates scale-to-zero savings.
   - Upgrading vCPU/memory tiers across all replicas.
4. **Log Analytics / Application Insights Ingestion**:
   - Logging full LLM prompts, retrieved chunks, or HTTP bodies at `INFO` level on every request (Log Analytics bills per GB ingested).
5. **Retry Storms & Cross-Region Egress**:
   - High retry counts without exponential backoff/circuit breaking multiply upstream token/RU/Function charges during partial outages.
