# Engineering Truth Graph (ETG)

The **Engineering Truth Graph (ETG)** is MindLayer's lightweight, portable, evidence-backed representation of how a software system actually fits together across application code, cloud infrastructure, identity boundaries, data contracts, AI pipelines, and tests.

It requires **no graph database**, no daemon, and no external service — just versionable JSON (`graph.schema.json`) or append-friendly JSON Lines (`.jsonl`).

---

## Core Design Principles

1. **Partial beats hallucinated**: A 40% complete graph where every edge is backed by verified file paths and line numbers is far more valuable than a 100% comprehensive graph containing guessed links.
2. **Every edge carries evidence**: An edge without at least one concrete `evidence` record fails schema validation (`scripts/etg.py validate`).
3. **Explicit epistemic state**: Every node and edge is classified as:
   - `VERIFIED` — Directly confirmed in code, IaC, config, tests, or authorized runtime data.
   - `INFERRED` — Derived logically from partial evidence (e.g., naming convention or indirect reference) and flagged for verification.
   - `UNVERIFIED` — Declared or suspected, but backing artifacts were not inspected or are inaccessible.
   - `STALE` — Underlying evidence file changed (SHA-256 mismatch), shrank past `lineEnd`, or disappeared.
   - `CONTRADICTED` — Two sources disagree (e.g., code expects `AZURE_SEARCH_ENDPOINT`, Bicep defines `SEARCH_ENDPOINT`).
4. **Deterministic traversal + semantic discovery**: AI agents discover semantic relationships; `scripts/etg.py` executes deterministic graph traversal, cycle detection, transitive blast-radius calculation, stale-evidence checks, and snapshot diffs.
5. **Known gaps are first-class**: Every graph explicitly lists `knownGaps` (dynamic reflection, runtime feature flags, external repositories, opaque SaaS integrations) so consumers never mistake a partial graph for total visibility.

---

## Node & Relationship Taxonomy

Supported node `kind` values (33 types):
`application`, `service`, `module`, `function`, `api-endpoint`, `api-contract`, `infrastructure-resource`, `database`, `database-schema`, `data-partition`, `message-queue`, `event-publisher`, `event-consumer`, `scheduled-job`, `environment-variable`, `configuration-value`, `managed-identity`, `service-principal`, `role-assignment`, `permission`, `secret-reference`, `deployment-environment`, `ci-cd-pipeline`, `ai-model-deployment`, `ai-agent`, `agent-tool`, `prompt`, `vector-index`, `embedding-model`, `business-invariant`, `test`, `incident`, `architectural-decision`.

Supported `relationship` values (22 types):
`CALLS`, `DEPENDS_ON`, `READS_FROM`, `WRITES_TO`, `PUBLISHES_TO`, `SUBSCRIBES_TO`, `AUTHENTICATES_WITH`, `AUTHORIZED_BY`, `CONFIGURED_BY`, `DEPLOYED_TO`, `DEPLOYED_BY`, `PROTECTED_BY`, `IMPLEMENTS`, `VALIDATED_BY`, `CONSUMES`, `PRODUCES`, `INDEXES`, `RETRIEVES_FROM`, `USES_MODEL`, `VIOLATES`, `AFFECTS`, `REPLACES`.

---

## Example Edge

```json
{
  "source": "service:document-processing",
  "relationship": "PUBLISHES_TO",
  "target": "message-queue:document-events",
  "status": "VERIFIED",
  "discoveryMethod": "deterministic",
  "evidence": [
    {
      "type": "source-code",
      "locator": "src/services/documentProcessor.ts",
      "path": "src/services/documentProcessor.ts",
      "lineStart": 84,
      "lineEnd": 91,
      "observation": "ServiceBusSender sends message to queue 'document-events'"
    },
    {
      "type": "infrastructure",
      "locator": "infra/servicebus.bicep",
      "path": "infra/servicebus.bicep",
      "lineStart": 20,
      "lineEnd": 29,
      "observation": "Bicep provisions Microsoft.ServiceBus/namespaces/queues named 'document-events'"
    }
  ]
}
```

---

## Deterministic CLI Operations (`scripts/etg.py`)

```bash
# Validate graph structure and evidence completeness
python scripts/etg.py validate .mindlayer/architecture.json

# Compute transitive blast radius for modified nodes
python scripts/etg.py impact .mindlayer/architecture.json --nodes database-schema:orders

# Inspect direct, indirect, and reverse dependencies
python scripts/etg.py deps .mindlayer/architecture.json --node service:document-api

# Find all cross-service paths between two nodes
python scripts/etg.py paths .mindlayer/architecture.json --from application:web-ui --to vector-index:docs-index

# Detect circular dependencies
python scripts/etg.py cycles .mindlayer/architecture.json

# Detect stale or missing evidence files against current workspace
python scripts/etg.py stale .mindlayer/architecture.json --repo .

# Compare before and after graph snapshots
python scripts/etg.py diff before-graph.json after-graph.json
```
