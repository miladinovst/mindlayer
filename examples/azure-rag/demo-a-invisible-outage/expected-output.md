# Expected Output — Demo A (Invisible Production Outage)

- **Recommendation**: `BLOCKED_BY_VERIFIED_ISSUES`
- **Finding**: `[ML-CONTRACT-001]` (`HIGH | VERIFIED`) Environment variable contract mismatch: `'AZURE_SEARCH_ENDPOINT'` vs `'SEARCH_ENDPOINT'`
- **Evidence**:
  - `src/config.ts:7` reads `AZURE_SEARCH_ENDPOINT`
  - `infra/app.bicep:15` supplies `SEARCH_ENDPOINT`
- **After Fix (`fixed/`)**: `NO_ISSUES_DETECTED` (0 findings)
