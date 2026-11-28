# Azure Infrastructure, Messaging & Search Index Reversibility

## Problem Addressed
Many Azure resource properties are immutable or asynchronous. Reverting a Bicep/Terraform commit does not undo a deleted resource, an altered Cosmos DB partition key, a rebuilt Azure AI Search index, or incompatible messages already queued in Service Bus.

## High-Risk Azure Irreversibility Vectors
1. **Cosmos DB container `partitionKey` change**: Immutable. Replacing the container deletes all documents unless migrated via Change Feed / Data Factory into a new container first.
2. **Azure AI Search index schema breaking change** (changing field type, `filterable`, or `vectorSearchDimensions`): Requires deleting and recreating the index or using **index aliases** (`docs-live` -> `docs-v2`) for zero-downtime blue/green rollback.
3. **Service Bus / Event Grid message schema changes**: Messages produced by Version N before rollback remain in the queue/dead-letter queue when Version N-1 resumes consuming. Version N-1 must tolerate unknown fields or preserve old required fields during transition.
4. **Secret / key rotation**: Overwriting a Key Vault secret without retaining the previous version or dual-key grace window breaks in-flight tokens/connections on rollback.
5. **Bicep/Terraform resource rename**: Renaming a stateful resource (`storageAccount`, `sqlServer`, `cosmosAccount`) destroys and recreates it with empty state (in Terraform `destroy + create`) or orphans the old resource (in Bicep incremental mode).
6. **Azure OpenAI / Foundry model deployment deletion**: Deleting a baseline model deployment immediately prevents rolling back prompt/app code that still targets the old deployment name.
