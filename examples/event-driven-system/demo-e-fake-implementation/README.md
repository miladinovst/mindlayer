# Demo E: The Fake Implementation (Synthetic Example)

> **Synthetic Demonstration**: Synthetic AI-generated feature audit scenario created for MindLayer testing, not a real customer incident.

## Scenario
An application claims to implement end-to-end document upload, background Service Bus processing, and semantic search. The upload API returns HTTP `202 Accepted` with `{ status: "queued", documentId: ... }`, **but never persists the document or sends a message to Service Bus**.

## Run Deterministically
```bash
python skills/implementation-proof/scripts/check_implementation.py examples/event-driven-system/demo-e-fake-implementation/after
python skills/implementation-proof/scripts/check_implementation.py examples/event-driven-system/demo-e-fake-implementation/fixed
python -m unittest examples/event-driven-system/demo-e-fake-implementation/regression_test.py
```
