# Cloud & AI Cost Impact Assessment

- **Scope**: `<baseline vs proposed change>`
- **Pricing Basis**: `user-supplied` | `verified-official (<date>, <region>, <currency>)` | `symbolic-only (pricing not supplied)`
- **Recommendation**: `READY_FOR_REVIEW` | `BLOCKED_BY_VERIFIED_ISSUES` | `ADDITIONAL_VERIFICATION_REQUIRED`

## Detected Consumption Drivers
| Driver | Baseline (per request) | Proposed (per request) | Delta | Evidence |
| :--- | :--- | :--- | :--- | :--- |
| Chat LLM calls | `<n>` | `<m>` | `+<m-n>` | `<path>:<line>` |
| Embedding calls | `<n>` | `<m>` | `+<m-n>` | `<path>:<line>` |

## Monthly Cost Scenarios (or Symbolic Formula)
| Scenario | Monthly Requests | Baseline Cost | Proposed Cost | Monthly Delta |
| :--- | :--- | :--- | :--- | :--- |
| Low | `<R_low>` | `<cost / formula>` | `<cost / formula>` | `<delta>` |
| Expected | `<R_exp>` | `<cost / formula>` | `<cost / formula>` | `<delta>` |
| High | `<R_high>` | `<cost / formula>` | `<cost / formula>` | `<delta>` |

## Explicit Assumptions & Missing Inputs
- `<tokens per call, pricing source, region, currency, or missing unit prices>`

## Cost Optimization Recommendations
1. `<concrete fix — e.g., cache embeddings, batch reranking, bound agent loops>`
