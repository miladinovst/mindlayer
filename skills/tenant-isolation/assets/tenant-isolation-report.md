# Tenant Isolation Assessment Report

- **Scope**: `<target service / PR / files>`
- **Isolation Model**: `pooled-with-filter` | `siloed-per-tenant` | `hybrid` | `unverified`
- **Recommendation**: `BLOCKED_BY_VERIFIED_ISSUES` | `ADDITIONAL_VERIFICATION_REQUIRED` | `NO_ISSUES_DETECTED`

## Findings

### [ML-TENANT-001] `<Title>`
- **Severity**: `critical` | `high` | `medium` | `low`
- **Verification Status**: `VERIFIED` | `INFERRED` | `UNVERIFIED`
- **Affected Flow**: `<Auth Entry> -> <Service> -> <Data/Search/Cache Sink>`
- **Evidence**:
  - `<path>:<line>` — `<observation>`
- **Operational Impact**: `<cross-tenant data disclosure scenario>`
- **Disproof Checked**: `<ORM global filters / RLS / per-tenant index checks>`
- **Remediation**: `<server-derived tenant filter fix>`
- **Synthetic Defensive Test**: `<two-tenant test assertion>`

## Unknowns & External Controls
<!-- e.g., Database RLS policies or API Management policies not stored in this repo. -->
