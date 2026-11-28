# Expected Output — Demo C (Unexpected Cloud Bill)

- **Consumption Delta (N=5 docs/request)**:
  - Baseline: `1` chat call, `1` embedding call per request
  - Proposed: `6` chat calls (`+5`), `6` embedding calls (`+5`) per request
- **Pricing Behavior**:
  - Without supplied pricing flags: outputs `pricingBasis: "symbolic-only"`, exact symbolic formula, and missing pricing inputs (zero invented prices).
  - With supplied pricing (`$2.50/1M in`, `$10.00/1M out`, `$0.13/1M embed`): computes transparent Low (`10k`), Expected (`100k`), and High (`500k`) monthly deltas.
- **After Fix (`fixed/`)**: `delta: { chatCalls: 0, embeddingCalls: 0 }`, `NO_ISSUES_DETECTED`.
