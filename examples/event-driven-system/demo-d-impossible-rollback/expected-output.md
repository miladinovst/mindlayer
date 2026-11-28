# Expected Output — Demo D (Impossible Rollback)

- **Reversibility Verdict**: `IRREVERSIBLE_REQUIRES_ROLL_FORWARD_OR_BACKUP`
- **Recommendation**: `BLOCKED_BY_VERIFIED_ISSUES`
- **Finding**: `[ML-ROLLBACK-001]` (`CRITICAL | VERIFIED`) Irreversible drop-column of `'legacy_billing_tier'` breaks `workers/invoiceWorker.py:3`
- **After Fix (`fixed/`)**: `SAFE_TO_REVERT`, `NO_ISSUES_DETECTED`
