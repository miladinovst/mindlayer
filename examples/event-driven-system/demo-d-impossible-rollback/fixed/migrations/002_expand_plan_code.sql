-- Expand phase (safe & reversible): backfill plan_code without dropping legacy_billing_tier yet.
-- Drop legacy_billing_tier only in a subsequent Contract release after all workers stop reading it.
UPDATE accounts SET plan_code = COALESCE(plan_code, legacy_billing_tier) WHERE plan_code IS NULL;
