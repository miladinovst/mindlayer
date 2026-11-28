-- Baseline schema: legacy_billing_tier still in active use
CREATE TABLE accounts (
    id UUID PRIMARY KEY,
    plan_code VARCHAR(32) NOT NULL,
    legacy_billing_tier VARCHAR(32) NOT NULL
);
