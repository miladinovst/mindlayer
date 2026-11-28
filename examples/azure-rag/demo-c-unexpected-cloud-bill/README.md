# Demo C: The Unexpected Cloud Bill (Synthetic Example)

> **Synthetic Demonstration**: Synthetic AI agent cost-amplification scenario created for MindLayer testing, not a real customer incident.

## Scenario
An AI agent workflow adds per-document LLM reranking inside a `for` loop AND re-embeds every retrieved chunk per request. All functional tests pass — yet effective model calls jump from 1 chat + 1 embedding call per request to 6 chat + 6 embedding calls (assuming 5 chunks/request).

## Run Deterministically
```bash
# Symbolic mode (no invented pricing)
python skills/cost-impact/scripts/estimate_cost.py \
  --before examples/azure-rag/demo-c-unexpected-cloud-bill/before \
  --after examples/azure-rag/demo-c-unexpected-cloud-bill/after

# Scenario calculation with user-supplied example unit prices
python skills/cost-impact/scripts/estimate_cost.py \
  --before examples/azure-rag/demo-c-unexpected-cloud-bill/before \
  --after examples/azure-rag/demo-c-unexpected-cloud-bill/after \
  --price-input-per-1m 2.50 --price-output-per-1m 10.00 --price-embed-per-1m 0.13 \
  --region eastus2 --currency USD

python -m unittest examples/azure-rag/demo-c-unexpected-cloud-bill/regression_test.py
```
