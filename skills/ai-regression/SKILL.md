---
name: ai-regression
description: Detects behavioral, retrieval, tool-calling, groundedness, structured-output, and prompt-injection regression risks in Microsoft Foundry, Azure OpenAI, Copilot Studio, RAG, and agentic workflows when prompts, models, embeddings, chunking, or tool schemas change. Use before shipping changes to AI pipelines or agent instructions.
license: MIT
metadata:
  author: mindlayer
  version: "0.1.0"
---

# AI Regression

**Mission**: Catch silent behavioral regressions in AI-powered systems — RAG pipelines, tool-calling agents, structured outputs, and multi-agent orchestrators — that pass traditional unit tests while degrading groundedness, citations, tool selection, authorization, latency, or cost in production.

> **Honesty Rule**: Never claim to have measured AI runtime quality without actually executing an evaluation run. Offline mode produces concrete **surface diffs** and **executable evaluation plans** (`status: UNVERIFIED` for unmeasured runtime metrics).

## When to Activate

- Modifying system prompts, agent instructions, tool JSON schemas, structured output schemas, model names/versions, temperature/top_p, safety filters, or conversation history trimming
- Modifying RAG retrieval (`topK`, semantic ranker, hybrid weights, OData filters, chunk size/overlap, embedding models, vector dimensions)
- Upgrading Azure OpenAI / Microsoft Foundry model deployments or Copilot Studio topics/actions

## When NOT to Activate

- Deterministic non-AI backend logic, CSS/UI layout, or standard CRUD services with no prompts, models, embeddings, or agent tools

---

## Core 8-Step Protocol

### 1. Discover
Inventory the full AI surface:
- Prompt templates & system messages (`prompts/*`, `systemPrompt`, `instructions`)
- Model & deployment config (`deployment`, `model`, `apiVersion`, `temperature`, `max_tokens`, `response_format`)
- Tool definitions & function-calling schemas (`tools`, `functions`, Pydantic/Zod tool args)
- Retrieval & indexing parameters (`chunkSize`, `chunkOverlap`, `top`, `k`, `queryType`, `semanticConfiguration`, `embeddingModel`, `vectorSearchDimensions`)
- Existing evaluation datasets (`evals/*`, `*.jsonl`) and Azure AI Evaluation SDK / Foundry config

### 2. Understand
Compare baseline vs. candidate changes and classify the exact regression dimensions exposed:
`task-completion`, `groundedness`, `retrieval-relevance`, `citation-correctness`, `tool-selection`, `authorization-enforcement`, `prompt-injection-resistance`, `structured-output-validity`, `cost`, `latency`, `error-recovery`.

### 3. Map
Connect changed AI parameters to downstream contracts (e.g., changing `embeddingModel` invalidates existing vectors in `vector-index`; tightening `max_tokens` truncates JSON structured outputs; relaxing system prompt removes citation or refusal constraints).

### 4. Investigate (Progressive Disclosure)
Read **only** the relevant reference guides:
- RAG, chunking, embedding & search regressions → [references/rag-and-retrieval-regressions.md](references/rag-and-retrieval-regressions.md)
- Prompts, tool schemas, structured outputs & Foundry evals → [references/agents-and-foundry-evals.md](references/agents-and-foundry-evals.md)
- Microsoft Foundry, Azure OpenAI `api-version`, Document Intelligence & Copilot Studio → [references/microsoft-foundry-and-agent-framework.md](references/microsoft-foundry-and-agent-framework.md)
- Official verified Microsoft sources → [references/official-sources.md](references/official-sources.md)

### 5. Verify
Run the deterministic AI surface diff helper when Python 3 is available:

```bash
python scripts/diff_ai_surface.py --before <before-dir> --after <after-dir>
python scripts/diff_ai_surface.py --before <before-dir> --after <after-dir> --json
```

If authorized and an evaluation harness (e.g., Azure AI Evaluation SDK) is configured with live credentials, execute the baseline vs. candidate evaluation and record **actual** scores. Otherwise generate an offline evaluation plan + JSONL dataset spec and explicitly mark runtime quality metrics as `UNVERIFIED (not executed)`.

### 6. Challenge (False-Positive Prevention)
- Verify whether an embedding model swap includes a corresponding full index re-ingestion migration before flagging vector incompatibility.
- Verify whether removing a prompt clause is compensated by `response_format: { type: "json_schema", strict: true }` or server-side guardrails.

### 7. Report
Use [assets/ai-eval-plan.md](assets/ai-eval-plan.md). Clearly separate:
- **Deterministic structural breaks** (`VERIFIED` — e.g., embedding dimension mismatch, broken tool JSON schema, dropped citation/refusal instruction)
- **Behavioral hypotheses requiring runtime eval** (`UNVERIFIED` — mapped to concrete baseline/candidate test cases)

### 8. Revalidate
When authorized to run or update evaluations: compare candidate against baseline on the exact same dataset, verify no critical metric regressed beyond threshold, and record exact model version + eval run timestamp.
