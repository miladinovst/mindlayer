# AI Token, Agent-Loop & Embedding Cost Drivers

## Problem Addressed
An AI workflow change can preserve 100% functional correctness while multiplying monthly Azure OpenAI / Foundry spend by 4x–20x through hidden per-request LLM fan-out or redundant embedding generation.

## High-Impact Patterns to Inspect
1. **Redundant per-request embedding generation**:
   - Re-embedding static documents, system prompts, or identical user queries on every request instead of caching query embeddings or pre-computing document embeddings at ingestion time.
2. **LLM calls inside `for` / `map` / `Promise.all` loops**:
   - Calling `chat.completions.create()` once per retrieved document (e.g., 10 chunks -> 10 extra LLM calls per user query) instead of a single batched prompt or Azure AI Search semantic ranker.
3. **Unbounded agent reflection / tool-retry loops**:
   - Multi-step agent loops (`while (!done)`) re-sending the entire growing conversation history on every turn — token cost grows quadratically $O(k^2)$ with turn count $k$.
4. **Over-provisioned model selection**:
   - Routing simple classification, query-rewriting, or JSON extraction tasks to a frontier reasoning model instead of a small/mini model deployment.
5. **Context bloat**:
   - Increasing `topK` from `5` to `25` or injecting raw un-trimmed JSON tool outputs into every turn.

## Transparent Calculation Formula
$$\text{Monthly Cost} = R \times \left( \frac{C_{\text{chat}} \cdot T_{\text{in}}}{10^6} \cdot P_{\text{in}} + \frac{C_{\text{chat}} \cdot T_{\text{out}}}{10^6} \cdot P_{\text{out}} + \frac{C_{\text{embed}} \cdot T_{\text{embed}}}{10^6} \cdot P_{\text{embed}} \right)$$

Where $R$ = monthly requests, $C_{\text{chat}}$ = chat calls/request, $T_{\text{in}}, T_{\text{out}}$ = average tokens/call, and $P_{\text{in}}, P_{\text{out}}, P_{\text{embed}}$ = verified or user-supplied unit prices per 1M tokens for the exact model, deployment type (Standard vs. Global Standard vs. Provisioned), region, and currency.
