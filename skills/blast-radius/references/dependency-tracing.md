# Dependency & Cross-Service Ripple Tracing

## Problem Addressed
Static IDE "Find All References" stops at language boundaries. It misses HTTP callers, Service Bus consumers, Azure Function bindings, database readers, AI tool schemas, and CI/CD pipelines that break when a producer changes.

## Files & Evidence to Inspect
- **Code boundaries**: Exported symbols, DTO interfaces, OpenAPI specs (`openapi.yaml`), JSON schemas, route handlers, GraphQL schemas.
- **Async messaging boundaries**: Queue/topic names, event `type`/`eventType` strings, message payload keys, dead-letter handlers, idempotency keys.
- **Data boundaries**: SQL migrations (`*.sql`, Prisma/EF Core migrations), Cosmos DB document shapes & partition keys, Azure AI Search index schemas.
- **Infrastructure boundaries**: Bicep `output` names consumed by sibling modules or GitHub Actions (`steps.<id>.outputs.*`), Terraform `output` blocks, Key Vault secret names.
- **AI boundaries**: Tool JSON schemas passed to LLMs, system prompt output-format contracts, structured output Zod/Pydantic models.

## Verification Strategy
1. Classify the change as **Additive** (usually safe), **Behavioral** (requires caller semantics check), or **Destructive/Narrowing** (renaming/removing fields, tightening validation, changing types/status codes).
2. Trace 1-hop direct consumers across every boundary (code import, HTTP route string, queue name, table/collection name, env var name).
3. Trace 2+ hop transitive dependents (e.g., `SQL column -> background worker -> webhook -> billing report`) using the Engineering Truth Graph when available.
4. Record every unobservable boundary (public API consumers, Power Automate flows, external microservices) under **Unknown Dependencies**.

## Common False Positives
- Additive optional properties in JSON payloads unless a consumer uses strict schema validation (`additionalProperties: false` or Zod `.strict()`).
- Renaming internal private helpers that are never exported or reflected.
- Changes confined to deprecated/unreferenced legacy modules (verify no CI job or cron invokes them first).

## Remediation & Re-verification
Use expand-and-contract patterns for breaking schemas, version HTTP/event contracts, and add contract tests covering both producer and consumer.
