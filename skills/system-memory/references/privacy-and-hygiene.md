# Privacy, Secret Hygiene & User Control

## Hard Prohibition List (Never Store in `.mindlayer/`)
- API keys, SAS tokens, OAuth access/refresh tokens, client secrets, private keys
- Database connection strings with embedded credentials
- Customer PII, tenant document contents, or production log payloads
- Unredacted email addresses or internal credentials

## User Control Guarantees
- **Opt-in only**: `.mindlayer/` is never created without explicit user authorization (`--authorize-write`).
- **Disable without deletion**: Setting `"enabled": false` in `.mindlayer/manifest.json` causes MindLayer skills to ignore stored memory immediately.
- **Plain-text transparency**: All files are human-readable JSON/JSONL suitable for code review or `.gitignore` exclusion depending on team policy.
- **Secret scanner**: `scripts/memory_store.py` rejects any record containing known token/key patterns before writing.
