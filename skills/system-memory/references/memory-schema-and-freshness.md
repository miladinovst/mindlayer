# System Memory Schema, Provenance & Incremental Freshness

## Problem Addressed
Generic LLM memory files (`MEMORY.md` dumps) quickly fill with stale prose, guesses, and contradictions. MindLayer stores structured, schema-versioned engineering facts where every record carries exact provenance and verifiable freshness.

## Provenance Standard
Every entry in `architecture.json`, `contracts.json`, `invariants.json`, and `decisions.json` MUST include:
- Stable ID (`INV-001`, `CTR-ENV-001`, `ADR-001`, `service:document-api`)
- Explicit epistemic status (`VERIFIED`, `INFERRED`, `UNVERIFIED`, `STALE`, `CONTRADICTED`)
- At least one `evidence` object containing `path` / `locator`, `lineStart`/`lineEnd` when applicable, `observation`, and optional `contentSha256`

## Example Invariant (`invariants.json`)
```json
{
  "id": "INV-001",
  "statement": "All document searches must enforce tenant isolation using verified JWT tenantId.",
  "status": "VERIFIED",
  "scope": "document-search",
  "severityIfViolated": "critical",
  "evidence": [
    {
      "type": "documentation",
      "locator": "docs/security-requirements.md",
      "path": "docs/security-requirements.md",
      "lineStart": 12,
      "lineEnd": 18,
      "observation": "Security requirement specifies mandatory OData tenantId filter on every search query."
    }
  ]
}
```

## Incremental Staleness Detection
Instead of rebuilding all knowledge on every session:
1. Hash each referenced file (`contentSha256`) when recording verified evidence.
2. On future runs, `scripts/memory_store.py stale` checks only the files cited in `.mindlayer/`.
3. If a file changed, shrank past `lineEnd`, or was deleted, mark only the dependent facts `STALE` and prompt incremental re-verification of those specific files.
