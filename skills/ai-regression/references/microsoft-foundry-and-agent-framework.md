# Microsoft Foundry, Azure OpenAI, Document Intelligence & Copilot Studio Regressions

## Problem Addressed
Microsoft AI workloads stack multiple managed services — Azure Document Intelligence (`prebuilt-layout`), Azure AI Search, Azure OpenAI / Microsoft Foundry model deployments, Azure AI Content Safety, and Copilot Studio. A small configuration or `api-version` change in one layer silently degrades downstream quality, breaks structured JSON parsing, or causes unexpected `400`/`429` failures in production.

## High-Impact Microsoft AI Failure Modes
1. **`api-version` and model capability drift**:
   - Using `response_format: { type: "json_schema", strict: true }` or reasoning parameters (`reasoning_effort`, `max_completion_tokens` vs deprecated `max_tokens`) against an older `api-version` or older model snapshot fails with HTTP `400 BadRequest` in Azure OpenAI / Foundry.
   - Switching `max_tokens` to `max_completion_tokens` on reasoning models (`o1`/`o3`/`o4-mini` series) is mandatory; legacy `temperature` parameters are rejected on reasoning models.
2. **Deployment SKU & quota throttling (`Standard` vs `GlobalStandard` vs `ProvisionedManaged`)**:
   - Moving a deployment from `GlobalStandard` to regional `Standard` drastically reduces TPM quota and triggers `429 RateLimitReached` during agent bursts unless retry-after backoff and fallback deployments exist.
3. **Azure AI Content Safety filter regressions**:
   - Tightening prompt shield or category thresholds (`hate`, `self_harm`, `sexual`, `violence`) on medical, legal, cybersecurity, or HR RAG workloads causes sudden `content_filter` refusals (`finish_reason: "content_filter"`). Ensure error handlers distinguish content-filter blocks from generic 500s.
4. **Azure Document Intelligence chunking & table preservation**:
   - Switching `prebuilt-read` <-> `prebuilt-layout` (`outputContentFormat: "markdown"`) alters Markdown table boundaries and header extraction, changing RAG retrieval recall on financial/contract PDFs.
5. **Copilot Studio & Microsoft Agent Framework tool contracts**:
   - Changing an OpenAPI connector action's response schema, field casing, or description alters Copilot Studio generative orchestration tool selection without throwing a compile-time error.

## Common False Positives
- Migrating from API key auth to `DefaultAzureCredential` (`https://cognitiveservices.azure.com/.default` scope) does NOT change model behavior — verify `Cognitive Services OpenAI User` (`5e0bd9bd-7b93-4f28-af87-19fc36ad61bd`) is assigned, do not flag behavioral regression.

## Verification Strategy
Diff `apiVersion`, `sku.name`, `model.name`, `model.version`, `response_format`, `outputContentFormat`, and tool OpenAPI specs. Mark runtime quality metrics `UNVERIFIED (not executed)` until evaluated via Microsoft Foundry / `azure-ai-evaluation` SDK against a baseline JSONL dataset.
