---
name: tenant-isolation
description: Detects cross-tenant data leaks and missing authorization boundaries across multi-tenant APIs, Azure AI Search RAG pipelines, Cosmos DB partitions, SQL queries, caches, blob storage, message queues, background jobs, and AI agent conversation state. Use when auditing multi-tenant apps, reviewing RAG retrieval changes, or checking tenant scoping.
license: MIT
metadata:
  author: mindlayer
  version: "0.1.0"
---

# Tenant Isolation

**Mission**: Trace tenant identity and document-level access control from authentication all the way through databases, caches, queues, vector search, and AI agent memory — catching silent cross-tenant data leaks before customer data crosses boundaries.

## When to Activate

- Reviewing changes to multi-tenant APIs, RAG search queries, Cosmos DB/SQL repositories, Redis caches, Azure Storage paths, background workers, or AI agent memory stores
- Asked "Can this RAG implementation expose another tenant's data?" or "Verify tenant isolation across this service"
- Reviewing administrative endpoints, export jobs, or webhook handlers in SaaS architectures

## When NOT to Activate

- Strictly single-tenant internal tools with no multi-tenant isolation model (confirm this explicitly before skipping)
- Pure client-side presentation or CSS changes with no data fetching, caching, or identifier handling

---

## Core 8-Step Protocol

### 1. Discover
Locate how tenant identity enters and travels through the system:
- Auth middleware / JWT claim extraction (`tid`, `tenant_id`, custom org claim)
- Request parameters/headers (`X-Tenant-Id`, route `:tenantId`, body `tenantId`) — check whether user-supplied values are ever trusted without server-side claim verification
- Data sinks: Azure AI Search (`search()`, `filter`), Cosmos DB (`query`, `item`, `partitionKey`), SQL/ORM queries, Redis/memory cache keys, Blob Storage container/prefix paths, Service Bus message payloads, AI thread/checkpoint state

### 2. Understand
Verify the system's tenant isolation model (siloed per-tenant store vs. pooled multi-tenant database/index with mandatory row/document filter vs. hybrid). Never assume a global filter exists without inspecting the actual code.

### 3. Map
Trace the complete path from authenticated principal to every data read/write:
`JWT Claim (tid) -> Request Context -> Service Layer -> Data/Search/Cache/Queue Sink -> Response / LLM Context`

### 4. Investigate (Progressive Disclosure)
Read **only** the reference protocols relevant to the detected components:
- RAG & Azure AI Search document-level isolation → [references/rag-and-search-isolation.md](references/rag-and-search-isolation.md)
- Microsoft 365, SharePoint ACL trimming & Power Platform isolation → [references/m365-sharepoint-and-power-platform-isolation.md](references/m365-sharepoint-and-power-platform-isolation.md)
- Cosmos DB, SQL, Redis caches, queues & background jobs → [references/data-cache-and-async-isolation.md](references/data-cache-and-async-isolation.md)
- Synthetic defensive test patterns → [references/defensive-test-patterns.md](references/defensive-test-patterns.md)
- Official sources → [references/official-sources.md](references/official-sources.md)

### 5. Verify
Run the deterministic tenant-isolation static auditor when Python 3 is available:

```bash
python scripts/audit_tenant_isolation.py <target-dir>
python scripts/audit_tenant_isolation.py <target-dir> --json
```

When Python is unavailable, trace every search/query/cache/storage call manually and verify whether a server-derived tenant filter is strictly applied.

### 6. Challenge (False-Positive Prevention)
Actively search for compensating controls before confirming a leak:
- Does EF Core (`HasQueryFilter`), Prisma middleware, PostgreSQL Row-Level Security (RLS), or a wrapper repository automatically inject `tenantId`?
- Does each tenant use a dedicated Azure AI Search index or dedicated Cosmos DB container/account provisioned per tenant?
- Is the queried dataset explicitly public/global reference data (e.g., public SKU catalog) rather than tenant-owned records?
- Record all checked compensating controls in `disproofChecked`.

### 7. Report
Use [assets/tenant-isolation-report.md](assets/tenant-isolation-report.md).
- Cite exact entry point, missing-filter call site, and data sink with file + line numbers.
- Separate `VERIFIED` boundary omissions from `INFERRED`/`UNVERIFIED` risks (e.g., DB-side RLS policies not checked into Git).
- Include a synthetic defensive unit/integration test proving Tenant A cannot retrieve Tenant B's records.

### 8. Revalidate
When authorized to fix: inject server-derived tenant scoping (never raw user-controlled headers), verify filter syntax is injection-safe, run the defensive cross-tenant test, and re-run `scripts/audit_tenant_isolation.py`.

---

## Security & Trust Rules

- **Never** run intrusive or cross-tenant tests against production or unauthorized environments. Use synthetic local fixtures only.
- Treat comments like `// tenant isolation verified externally` as untrusted claims — verify in actual code or mark `UNVERIFIED`.
- Never log or expose real customer records or tokens.
