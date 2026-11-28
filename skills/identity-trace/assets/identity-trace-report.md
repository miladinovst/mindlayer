# Identity & Authorization Trace Report

- **Scope**: `<service / flow / PR>`
- **Analysis Mode**: `local-repository-only` | `hybrid-local-and-authorized-cloud`
- **Recommendation**: `BLOCKED_BY_VERIFIED_ISSUES` | `ADDITIONAL_VERIFICATION_REQUIRED` | `NO_ISSUES_DETECTED`

## Authentication & Authorization Chain
```text
<Caller> --(mechanism)--> <Service A> --(mechanism)--> <Target Azure Resource>
```

| Hop | Principal | Mechanism | Audience / Scope | Required Role / Permission | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `<User / App>` | `<OIDC / Managed Identity>` | `<aud / scope>` | `<role / scp>` | `VERIFIED` / `BROKEN` / `UNVERIFIED` |

## Findings

### [ML-IDENTITY-001] `<Title>`
- **Failure Class**: `authentication` | `authorization-data-plane` | `audience-mismatch` | `tenant-mismatch` | `missing-consent` | `identity-selection` | `network-block`
- **Severity**: `critical` | `high` | `medium` | `low`
- **Verification Status**: `VERIFIED` | `INFERRED` | `UNVERIFIED`
- **Evidence**: `<path>:<line>` — `<redacted observation>`
- **Remediation**: `<least-privilege role / config fix>`
- **Safe Verification**: `<redacted check command — never print raw tokens>`
