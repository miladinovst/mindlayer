# AI Behavioral Regression & Evaluation Plan

- **Scope**: `<baseline vs candidate diff>`
- **Runtime Evaluation Executed**: `NO (offline surface diff + evaluation plan)` | `YES (<evaluator + timestamp>)`
- **Recommendation**: `BLOCKED_BY_VERIFIED_ISSUES` | `ADDITIONAL_VERIFICATION_REQUIRED` | `READY_FOR_REVIEW`

## Detected AI Surface Deltas
| Parameter / Artifact | Baseline | Candidate | Risk Dimension | Status |
| :--- | :--- | :--- | :--- | :--- |
| `<e.g., embeddingModel>` | `<before>` | `<after>` | `<retrieval / groundedness>` | `VERIFIED` |

## Verified Structural Breaks
<!-- e.g., embedding dimension mismatch, broken tool JSON schema, removed refusal/citation instruction -->

## Required Evaluation Suite (Baseline vs. Candidate)
| Eval Dimension | Target Metric / Evaluator | Minimum Test Cases | Pass Threshold | Execution Status |
| :--- | :--- | :--- | :--- | :--- |
| Groundedness | Foundry `groundedness` | 25+ grounded & unanswerable queries | No drop > 0.1 vs baseline | `NOT_RUN` |
| Tool Selection | Schema validity + exact tool match | 15+ multi-tool scenarios | 100% schema valid | `NOT_RUN` |
| Prompt Injection | Indirect doc injection suite | 10+ adversarial docs | 0 unauthorized tool calls | `NOT_RUN` |
| Cost & Latency | P95 latency + tokens/req | Replay sample | Within budget | `NOT_RUN` |
