# Demo D: The Impossible Rollback (Synthetic Example)

> **Synthetic Demonstration**: Synthetic event-driven + SQL migration scenario created for MindLayer testing, not a real customer incident.

## Scenario
A SQL migration drops `legacy_billing_tier` from `accounts` in a single release, while an active Azure Function background worker (`workers/invoiceWorker.py`) still selects `legacy_billing_tier`. Reverting the application commit cannot restore dropped column data, and rolling deployments fail immediately.

## Run Deterministically
```bash
python skills/rollback-plan/scripts/analyze_rollback.py examples/event-driven-system/demo-d-impossible-rollback/after
python skills/rollback-plan/scripts/analyze_rollback.py examples/event-driven-system/demo-d-impossible-rollback/fixed
python -m unittest examples/event-driven-system/demo-d-impossible-rollback/regression_test.py
```
