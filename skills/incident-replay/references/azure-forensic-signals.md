# Azure Forensic Signals & Exported Telemetry

## Key Exported Artifacts to Correlate
1. **Application Insights (`requests`, `dependencies`, `exceptions`, `traces`)**:
   - Correlate by `operation_Id` to trace a failing HTTP request down to the exact failing Azure SDK dependency (`401`/`403`/`429`/`503`) and latency spike.
2. **Azure Activity Log & Resource Graph Change Analysis**:
   - Captures out-of-band Portal edits (App Setting renames, firewall toggles, RBAC removals, SKU downgrades) invisible in Git history.
3. **Azure Container Apps / App Service Revision Logs**:
   - Distinguish **revision startup/probe failures** (crash loop before serving traffic) from **runtime dependency failures** (healthy revision returning 500s).
4. **Azure Service Bus Dead-Letter Queue (DLQ) headers**:
   - `DeadLetterReason` and `DeadLetterErrorDescription` distinguish deserialization failures from max-delivery-count downstream timeouts.

## Redaction Mandate
Before quoting exported logs into any report, scrub `Authorization: Bearer ...`, `api-key`, `sig=`, `AccountKey=`, `SharedAccessKey=`, and PII.
