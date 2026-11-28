# Data Stores, Caches, Queues & Async Tenant Isolation

## Problem Addressed
Tenant boundaries often hold on synchronous HTTP endpoints but break in secondary paths: Redis caches, Cosmos DB cross-partition queries, blob storage URLs, Service Bus background workers, and admin routes.

## Files & Evidence to Inspect
1. **Cosmos DB**:
   - Cross-partition queries (`enableCrossPartitionQuery: true` or omitted `partitionKey`) without an explicit `WHERE c.tenantId = @tenantId` clause.
   - Point reads `container.item(id, partitionKey)` where `partitionKey` comes from request body instead of verified auth context.
2. **SQL / ORMs**:
   - Raw SQL (`$queryRaw`, `FromSqlRaw`, `cursor.execute`) bypassing ORM global query filters (`HasQueryFilter` / Prisma middleware).
   - Direct `findById(req.params.id)` (IDOR) without `AND tenant_id = ?`.
3. **Caches (Redis / in-memory / LLM semantic cache)**:
   - Cache keys omitting `tenantId`, e.g., `cache.get(\`doc:\${docId}\`)` or semantic prompt cache keyed solely on embedding vector without tenant namespace.
4. **Azure Blob Storage**:
   - Blob paths like `uploads/${fileName}` instead of `${tenantId}/${fileName}` or SAS tokens scoped at container level (`sp=rl`) rather than blob/user-delegation level.
5. **Queues & Background Jobs**:
   - Service Bus / Storage Queue messages omitting `tenantId` or worker processing messages without validating that the target record belongs to the message's `tenantId`.
6. **Admin & Export Endpoints**:
   - Missing explicit role check (`roles.includes("PlatformAdmin")`) on endpoints that accept arbitrary `tenantId` query parameters.

## Common False Positives
- Database-enforced PostgreSQL Row-Level Security (`CREATE POLICY ...`) with `SET LOCAL app.current_tenant` applied per transaction in verified middleware.
- EF Core `IgnoreQueryFilters()` used intentionally inside a role-gated system maintenance job (verify role check!).

## Remediation & Re-verification
Namespace all cache keys (`tenant:{tid}:...`), require `tenantId` in repository interfaces, enforce parameterized tenant predicates on every query, and add synthetic cross-tenant IDOR regression tests.
