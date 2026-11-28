-- Proposed unsafe migration: drops legacy_billing_tier while invoiceWorker still reads it!
ALTER TABLE accounts DROP COLUMN legacy_billing_tier;
