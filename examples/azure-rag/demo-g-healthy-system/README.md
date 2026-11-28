# Demo G: The Healthy Reference System (Synthetic Example — False-Positive Control)

> **Synthetic Demonstration**: Clean, correctly implemented reference Azure RAG service used to prove MindLayer avoids false positives.

## What Is Properly Implemented
- Environment variables match 1:1 between `src/app.ts` and `infra/main.bicep`
- Dockerfile `EXPOSE 8080` matches Container App `targetPort: 8080`
- `/healthz` route matches Bicep readiness probe `/healthz`
- Managed Identity has least-privilege data-plane role `Search Index Data Reader` (`1407120a-92aa-4202-b7e9-c0e197c71c8f`)
- Multi-tenant Azure AI Search query enforces server-derived `tenantId` OData filter
- Upload endpoint persists via real Service Bus `sendMessages()` and propagates errors
- Additive SQL migration (`ADD COLUMN ... NULL`) is safely reversible

## Run Deterministically (All 5 Auditors Must Report Zero Issues)
```bash
python -m unittest examples/azure-rag/demo-g-healthy-system/regression_test.py
```
