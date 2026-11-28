# RAG & Azure AI Search Multi-Tenant Isolation

## Problem Addressed
In multi-tenant RAG systems, authentication middleware verifies the caller's JWT (`200 OK`), yet the Azure AI Search query omits an OData `filter` scoping results to the caller's `tenantId` (and/or document ACL `groupIds`). Vector similarity search then retrieves another customer's private chunks and feeds them directly into the LLM prompt.

## Files & Evidence to Inspect
- **Search query sites**: `searchClient.search(...)`, `SearchClient.search(...)`, `vector_queries`, `filter=...`, `options.filter`
- **Index schema**: Ensure `tenantId` (and `allowedGroups` / `oid` if document-ACL enabled) is marked `"filterable": true` in the index schema!
- **Ingestion/indexing pipeline**: Verify every indexed chunk actually stamps `tenantId` from a trusted server source at index time.
- **Filter construction**: Check for OData filter injection (e.g., string-interpolating unvalidated input into `tenantId eq '${req.headers['x-tenant-id']}'`).

## Verification Strategy
1. Trace `tenantId` from validated JWT claim (`req.user.tenantId` / `claims.tid`) to every `search()` invocation.
2. Confirm `filter` is unconditionally constructed server-side (not skipped when `options.filter` is undefined or when a hybrid/vector-only code path is taken).
3. Verify `search()` calls never trust client-supplied `req.body.tenantId` or `req.query.tenantId` without strict equality against the authenticated principal's tenant.
4. Check AI agent conversation history / memory stores (`threadId`, `sessionId`, semantic cache): verify cache keys and thread lookups include `tenantId`.

## Common False Positives
- **Index-per-tenant architecture**: Application constructs `new SearchClient(endpoint, `docs-${verifiedTenantId}`, cred)` where every tenant has a physically separate index. (Still verify `verifiedTenantId` comes from the verified token and is strictly sanitized!)
- **Public documentation RAG**: Index explicitly holds only public non-tenant knowledge base articles.

## Microsoft-Specific Constraints
- Azure AI Search **pre-filtering** (default `VectorFilterMode.PRE_FILTER`) filters before vector KNN ranking; using `POST_FILTER` can degrade recall or return empty sets on sparse tenants, though it still enforces isolation.
- In OData filters, single quotes inside string literals must be escaped (`''`), or better yet validate tenant IDs as strict GUIDs (`^[0-9a-fA-F-]{36}$`) before embedding in `tenantId eq '<guid>'`.

## Remediation & Re-verification
Enforce a mandatory server-derived `tenantId` parameter in a centralized `TenantScopedSearchClient` wrapper that rejects empty tenant IDs and unconditionally prepends `tenantId eq '<validated-guid>'`. Verify with a two-tenant fixture test.
