# Synthetic Defensive Multi-Tenant Tests

## Problem Addressed
Unit tests that only test a single `tenant-a` fixture never notice when a tenant filter is accidentally deleted during a refactor.

## Mandatory Two-Tenant Regression Pattern
Every multi-tenant read, search, cache, and agent memory endpoint should have a local synthetic test asserting:

1. **Seed two tenants**: `tenant-alpha` owns document `doc-alpha-secret`; `tenant-beta` owns document `doc-beta-public`.
2. **Query as `tenant-alpha`**:
   - Assert `search()` / `query()` passes an explicit filter restricting results to `tenant-alpha`.
   - Assert `doc-beta-public` is **never** returned or passed to the LLM context.
3. **Tampered input test (IDOR / header spoofing)**:
   - Authenticate as `tenant-alpha`, pass `X-Tenant-Id: tenant-beta` or `docId: doc-beta-public`.
   - Assert access is denied (`403`/`404`) or strictly scoped to `tenant-alpha`.
4. **Empty/missing tenant fail-closed test**:
   - Call the search/repository helper with missing or empty `tenantId`.
   - Assert it throws an explicit error rather than falling back to an unfiltered query.

## Safety Rule
Execute these tests **only** against local mocks, in-memory fakes, or dedicated local emulators — never against live staging or production tenants.
