# Azure AI Search & Cosmos DB Data Contracts

## Problem Addressed
Data-plane schemas are tightly coupled to application queries, yet IaC validation does not check whether code queries match provisioned Cosmos DB partition keys or Azure AI Search index schemas.

## Files & Evidence to Inspect
- **Cosmos DB**:
  - Bicep/ARM: `Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers` -> `resource.partitionKey.paths` (e.g., `["/tenantId"]`)
  - Terraform: `azurerm_cosmosdb_sql_container` -> `partition_key_paths` / `partition_key_path`
  - Code: `container.item(id, partitionKey)`, `container.items.create(doc)`, `PartitionKey(...)`
- **Azure AI Search**:
  - Index JSON / provisioning scripts: field names, `filterable: true`, `searchable: true`, `vectorSearchDimensions`, `vectorSearchProfile`
  - Code: `searchClient.search(query, { filter: "tenantId eq '...'", select: [...], vectorSearchOptions: { fields: [...] } })`
- **Azure OpenAI / Microsoft Foundry**:
  - Bicep: `Microsoft.CognitiveServices/accounts/deployments` -> `name`, `sku`, `properties.model.name`, `properties.model.version`
  - Code: deployment name passed to `AzureOpenAI({ deployment })` / `chat.completions.create({ model })`, embedding dimensions vs vector index dimensions.

## Verification Strategy
1. Compare Cosmos DB `partitionKey.paths` in IaC against the property path passed on every point read (`item(id, pk)`) and document write.
2. Compare every Azure AI Search `$filter` field in code against the index definition (`filterable: true` is mandatory; querying a non-filterable field causes HTTP 400 at runtime).
3. Compare embedding model output dimensions (e.g., `text-embedding-3-small` default 1536 vs `text-embedding-3-large` default 3072) against `vectorSearchDimensions` in the search index schema.

## Common False Positives
- Cosmos DB hierarchical partition keys (up to 3 levels, e.g., `["/tenantId", "/userId"]`) passed as an array `new PartitionKeyBuilder().add(...).add(...)` — check array order, not single-string equality.
- `text-embedding-3-*` supports explicit `dimensions` reduction parameter in the API call; verify whether code specifies `dimensions: 1536` before flagging a dimension mismatch with `text-embedding-3-large`.

## Microsoft-Specific Constraints
- Cosmos DB container partition key paths are **immutable** after container creation; fixing a mismatch in production requires data migration into a new container.
- Azure AI Search `filterable` / `vectorSearchDimensions` changes on existing fields generally require index rebuild and re-indexing.

## Remediation & Re-verification
Align partition key paths, index field attributes, and embedding dimensions in code or schema provisioning scripts. Add a contract test asserting the code's query fields match the checked-in index/container JSON definition.
