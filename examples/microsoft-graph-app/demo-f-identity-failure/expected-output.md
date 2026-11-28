# Expected Output — Demo F (Identity Failure)

- **Recommendation**: `BLOCKED_BY_VERIFIED_ISSUES`
- **Finding**: `[ML-IDENTITY-001]` (`CRITICAL | VERIFIED`) Managed Identity has control-plane `'Search Service Contributor'` (`7ca78c08-...`) but lacks Azure AI Search data-plane role (`1407120a-...`)
- **Distinction**: Authentication succeeds (valid Managed Identity token); downstream data-plane authorization fails (`403 Forbidden`).
- **After Fix (`fixed/`)**: `NO_ISSUES_DETECTED` (0 findings)
