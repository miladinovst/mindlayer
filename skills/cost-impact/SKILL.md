---
name: cost-impact
description: Identifies cloud and AI financial consequences of code or infrastructure changes before deployment — including extra Azure OpenAI / Foundry LLM calls, redundant embedding generation, Cosmos DB RU amplification, Function executions, container scaling, log ingestion, and retry storms. Produces transparent symbolic formulas or low/expected/high scenarios using supplied or verified pricing.
license: MIT
metadata:
  author: mindlayer
  version: "0.1.0"
---

# Cost Impact

**Mission**: Catch hidden code-driven and infrastructure-driven cloud bill spikes *before* deployment — especially AI agent loops, repeated embedding generation, cross-partition Cosmos DB queries, high-frequency timers, and unbounded retries.

> **Zero-Fabricated-Pricing Rule**: **Never invent current Azure pricing.** If verified or user-supplied unit prices (with region and currency) are unavailable, output explicit **symbolic cost formulas**, unit consumption deltas (e.g., `+3 chat calls/request`, `+1 embedding call/chunk`), and list the exact missing pricing inputs.

## When to Activate

- Reviewing changes that add or loop over LLM/embedding calls, RAG retrieval fan-out, Cosmos DB queries, Azure Functions triggers, Container Apps scaling, log verbosity, or retry logic
- Asked "Estimate the monthly cloud cost impact of this PR" or "Will this agent workflow blow up our Azure OpenAI bill?"

## When NOT to Activate

- Pure copy, styling, documentation, or local algorithm refactors with zero cloud API, compute, storage, logging, or AI model impact

---

## Core 8-Step Protocol

### 1. Discover
Identify every metered unit driver modified by the change:
- **AI consumption**: chat completion calls/request, average input/output tokens, prompt caching eligibility, embedding calls per query vs. per document chunk, multi-agent loop iterations (`maxIterations`)
- **Data consumption**: Cosmos DB cross-partition scans, `SELECT *` without projection, Storage transactions, Azure AI Search semantic ranker requests
- **Compute & scaling**: Container Apps `minReplicas`/`maxReplicas` + CPU/memory, Azure Functions execution count + duration, Timer CRON frequency changes
- **Observability & egress**: debug logging inside hot loops (Log Analytics GB/day ingestion), cross-region calls

### 2. Understand
Compare **baseline** unit consumption per request/event against **proposed** unit consumption. Clarify or explicitly state volume scenarios (`low`, `expected`, `high` monthly requests).

### 3. Map
Trace call multiplicity along the actual request path: e.g., `1 user request -> 1 query rewrite LLM call + 1 embedding call + N per-chunk rerank LLM calls + 1 synthesis LLM call = (2 + N) model calls/request`.

### 4. Investigate (Progressive Disclosure)
Read **only** the relevant reference guides:
- AI token, agent-loop & embedding cost amplification → [references/ai-and-rag-cost-drivers.md](references/ai-and-rag-cost-drivers.md)
- Azure AI Search replicas/Semantic Ranker, Cosmos DB RUs & Log Analytics FinOps → [references/azure-ai-search-and-cosmos-finops.md](references/azure-ai-search-and-cosmos-finops.md)
- Azure compute, Functions, Container Apps & retry cost drivers → [references/azure-infra-cost-drivers.md](references/azure-infra-cost-drivers.md)
- Official verified pricing & FinOps sources → [references/official-sources.md](references/official-sources.md)

### 5. Verify
Run the deterministic cost-amplification & calculator script when Python 3 is available:

```bash
# Detect code-level consumption regressions (symbolic mode when no pricing supplied)
python scripts/estimate_cost.py --before <before-dir> --after <after-dir>

# Compute transparent Low / Expected / High monthly cost deltas with supplied unit pricing
python scripts/estimate_cost.py --before <before-dir> --after <after-dir> \
  --requests-low 10000 --requests-expected 100000 --requests-high 500000 \
  --price-input-per-1m <USD> --price-output-per-1m <USD> --price-embed-per-1m <USD> \
  --region eastus2 --currency USD --json
```

### 6. Challenge
- Check whether an embedding cache, Redis cache, or Azure OpenAI prompt caching prevents repeated billing on identical inputs.
- Check whether a loop has a small bounded cap (e.g., `slice(0, 3)`) vs. unbounded array length.

### 7. Report
Use [assets/cost-impact-report.md](assets/cost-impact-report.md). Show:
- Baseline vs. Proposed unit consumption with exact file:line citations
- Explicit assumptions (tokens/call, volume scenarios, region, currency, pricing source)
- Low / Expected / High monthly delta table (or symbolic formula if pricing was not supplied/verified)
- Concrete cost-reduction remediation (caching, batching, smaller model routing, bounding retries)

### 8. Revalidate
When authorized to optimize: apply the caching/batching/single-call fix, verify behavior remains equivalent, and re-run `scripts/estimate_cost.py` to confirm the consumption delta drops back to baseline.
