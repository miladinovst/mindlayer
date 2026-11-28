# Azure AI Search, Cosmos DB & Log Analytics FinOps Cost Drivers

## Problem Addressed
Beyond LLM token bills, three Azure services routinely cause surprise 4-to-5-figure monthly bills after seemingly small code or Bicep edits: **Azure AI Search replicas/partitions/Semantic Ranker**, **Cosmos DB RU amplification & vector indexing**, and **Azure Monitor / Log Analytics ingestion**.

## High-Impact Azure Cost Drivers to Inspect
1. **Azure AI Search (Fixed + Metered Trap)**:
   - Billing scales multiplicatively by **`SKU × replicaCount × partitionCount`** (raising `replicaCount: 1 -> 3` and `partitionCount: 1 -> 2` multiplies fixed monthly Search cost by **6x**!).
   - Enabling `semanticSearch: 'standard'` bills per 1,000 semantic queries above the free tier — switching every autocomplete/typeahead keystroke to `queryType: 'semantic'` multiplies query volume dramatically.
   - Storing full raw documents AND large 3072-dim `float32` vectors (`vectorSearchDimensions: 3072`) without scalar/binary quantization (`scalarQuantization`) or `stored: false` on vector fields rapidly exhausts partition storage and forces tier upgrades.
2. **Azure Cosmos DB (RU/s & Query Fan-Out)**:
   - Removing `partitionKey` from a frequent query turns a ~3 RU point read into a cross-partition scan costing 10x–100x RUs per call.
   - Default Cosmos DB indexing policy indexes **every path (`/*`)** including large embedded text/vector arrays unless excluded (`excludedPaths: [{ path: "/embedding/*" }]` or dedicated `vectorIndexes`), inflating write RU cost and storage size.
   - Switching `throughput` vs `autoscaleSettings.maxThroughput` in Bicep alters minimum monthly baseline immediately.
3. **Azure Monitor / Application Insights / Log Analytics**:
   - Logging full RAG system prompts, retrieved chunks, or JSON tool payloads at `Information` level on every request can generate tens of GB/day of paid Log Analytics ingestion.
   - Recommend Application Insights adaptive sampling (`samplingSettings`) and excluding raw document content from default traces.

## Zero-Fabricated-Pricing Rule
Always report exact **unit multipliers** (`replicas × partitions`, `RU/query`, `GB/day`, `semantic queries/month`) and symbolic formulas unless verified official Azure Retail Prices API values (with region + currency + date) or user-supplied unit prices are provided.
