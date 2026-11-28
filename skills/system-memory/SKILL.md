---
name: system-memory
description: Preserves verified architectural knowledge, Engineering Truth Graph relationships, cloud contracts, business invariants, and architectural decisions inside an optional local .mindlayer/ directory with file-line provenance and automatic SHA-256 staleness detection across coding agents and sessions. Use when initializing, inspecting, refreshing, or querying persistent project engineering knowledge.
license: MIT
metadata:
  author: mindlayer
  version: "0.1.0"
---

# System Memory

**Mission**: Persist **verified, provenance-backed engineering truth** across coding agents, models, and sessions inside a transparent local `.mindlayer/` directory — replacing vague chat summaries with inspectable, staleness-checked architectural facts.

> **Explicit Consent & Privacy Rule**:
> - **Never** create or write `.mindlayer/` files silently — require explicit user authorization before initializing or updating persistent memory.
> - **Never** store raw secrets, API keys, production tokens, connection strings, or customer data.
> - Users can inspect, edit, delete, or disable `.mindlayer/` at any time.

## When to Activate

- User asks to initialize, save, update, refresh, inspect, or check staleness of `.mindlayer/` architectural memory
- Another MindLayer skill (`change-review`, `blast-radius`, `cloud-contracts`, `tenant-isolation`) checks whether fresh verified project invariants or contracts exist in `.mindlayer/`

## When NOT to Activate

- Storing casual chat preferences, personal notes, or unverified guesses
- Automatically mutating `.mindlayer/` during read-only reviews without explicit user permission

---

## Directory Layout (`.mindlayer/`)

```text
.mindlayer/
├── manifest.json       # Schema version, repo revision, freshness metadata, enabled flag
├── architecture.json   # Verified Engineering Truth Graph (nodes + edges with evidence)
├── contracts.json      # Verified code <-> infrastructure / identity / data contracts
├── invariants.json     # Verified business & security invariants (e.g., tenant isolation)
├── decisions.json      # Verified ADRs / architectural decisions with evidence
└── evidence.jsonl      # Append-only provenance records with optional SHA-256 hashes
```

---

## Core 8-Step Protocol

### 1. Discover
Check if `.mindlayer/` exists and whether `manifest.json` sets `"enabled": true`. If absent, never assume memory exists — ask the user before initializing.

### 2. Understand
Determine the user's goal: **inspect** existing verified facts, **check staleness** after code edits, **incrementally update** changed sections, or **initialize** a new store.

### 3. Map
Identify which files changed since `manifest.json.lastCommit` or whose SHA-256 hash no longer matches stored `evidence.jsonl` / `invariants.json` entries.

### 4. Investigate (Progressive Disclosure)
Read **only** the relevant reference guides:
- Schema, provenance & incremental update rules → [references/memory-schema-and-freshness.md](references/memory-schema-and-freshness.md)
- Privacy, secret hygiene & user control → [references/privacy-and-hygiene.md](references/privacy-and-hygiene.md)
- Official & standards sources → [references/official-sources.md](references/official-sources.md)

### 5. Verify
Run the deterministic memory store CLI when Python 3 is available:

```bash
# Read-only inspection and staleness check (default safe operations)
python scripts/memory_store.py status --repo <repo-path>
python scripts/memory_store.py stale --repo <repo-path>

# Write operations ONLY when explicitly authorized by the user:
python scripts/memory_store.py init --repo <repo-path> --authorize-write
```

### 6. Challenge
Never promote an `UNVERIFIED` or `INFERRED` observation into a `VERIFIED` stored invariant without real file+line evidence. Automatically downgrade facts referencing modified files to `STALE` until re-verified.

### 7. Report
Use [assets/memory-summary.md](assets/memory-summary.md). Show counts of `VERIFIED` vs `STALE` facts, modified files triggering staleness, and exact provenance paths.

### 8. Revalidate
When authorized to refresh stale entries: re-inspect only the changed files (incremental update, never blind full rebuild), recompute SHA-256 hashes, and update `manifest.json`.
