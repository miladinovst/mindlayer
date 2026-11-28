-- Safe additive nullable column migration (backward-compatible & reversible)
ALTER TABLE documents ADD COLUMN summary_version VARCHAR(16) NULL;
