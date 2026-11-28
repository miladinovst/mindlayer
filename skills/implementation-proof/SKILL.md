---
name: implementation-proof
description: Verifies whether AI-generated or human-written features actually work end to end rather than returning hardcoded success, swallowing exceptions, calling nonexistent SDK methods, or leaving UI buttons and backend handlers unwired. Use to audit claimed features, PR completions, or generated codebases before merge.
license: MIT
metadata:
  author: mindlayer
  version: "0.1.0"
---

# Implementation Proof

**Mission**: Prove that claimed functionality actually executes end to end — from UI/API entry point to real state mutation, queue dispatch, or downstream query — catching fake implementations, dead handlers, hallucinated SDK calls, and meaningless tests.

> **Neutrality Principle**: Evaluate **behavior, not authorship**. Never classify code as defective merely because AI may have generated it, and never assume human code is complete without tracing it.

## When to Activate

- Asked "Prove that this feature is actually implemented end to end", "Does this PR really work?", or "Audit this implementation for placeholders and stubs"
- Reviewing newly implemented features, migrations, or refactors where UI, API routes, background workers, and documentation claim completed capabilities
- Investigating suspiciously green test suites that may only assert mocked happy paths

## When NOT to Activate

- Early architecture sketches or explicit WIP RFC branches where stubs are intentionally declared by the user as unfinished scaffolding
- Pure copy, styling, or formatting edits

---

## Core 8-Step Protocol

### 1. Discover
List every **claimed capability** from the user prompt, PR description, README/docs, UI controls, and API routes. Inventory installed SDK versions from `package.json`/lockfiles, `pyproject.toml`/`requirements.txt`, or `*.csproj`.

### 2. Understand
Define the concrete **observable outcome** each feature must produce (e.g., document persisted in Blob Storage + Service Bus message enqueued + record searchable in Azure AI Search).

### 3. Map
Trace each feature end to end:
`Entry Point (UI button / HTTP route / CLI) -> Controller/Handler -> Service/Domain Logic -> Persistence / External SDK / Queue -> Response & Failure Path`

### 4. Investigate (Progressive Disclosure)
Read **only** the reference protocols relevant to what you observe:
- Fake implementations, stubs & swallowed errors → [references/stub-and-fake-detection.md](references/stub-and-fake-detection.md)
- SDK method & import verification → [references/sdk-and-test-verification.md](references/sdk-and-test-verification.md)
- Official sources → [references/official-sources.md](references/official-sources.md)

### 5. Verify
Run the deterministic implementation-proof scanner when Python 3 is available:

```bash
python scripts/check_implementation.py <target-dir>
python scripts/check_implementation.py <target-dir> --json
```

Complement the script by:
- Inspecting actual handler bodies end to end (do not stop at route registration!).
- Checking every imported SDK symbol against installed `node_modules`/`site-packages` or official docs when available.
- Running existing tests (only when authorized) and inspecting whether test assertions actually verify state changes instead of tautologies (`expect(true).toBe(true)`).

### 6. Challenge (False-Positive Prevention)
Before flagging a defect, actively try to disprove it:
- Is a `TODO` merely a future optimization comment inside an otherwise working handler?
- Is an empty catch block intentionally ignoring a documented idempotent 404/409 cleanup error?
- Is a mock/stub file located inside `tests/`, `__mocks__/`, or `stories/` where fake responses are expected?
- Record checked explanations in `disproofChecked`.

### 7. Report
Use [assets/proof-report.md](assets/proof-report.md).
- Present a **Feature Traceability Matrix** (`Claimed Feature | Entry Point | Persistence/Action | Failure Path | Status`).
- Cite exact file paths and line ranges for every broken link, hardcoded success response, or hallucinated SDK call.
- Clearly distinguish `VERIFIED` broken behavior from `UNVERIFIED` runtime paths (e.g., when live Azure SDK calls cannot be executed locally).

### 8. Revalidate
When authorized to fix or add verification tests: replace the stub with real behavior or wire the missing handler, execute a focused integration/unit test that fails before the fix and passes after, and update the proof matrix.

---

## Security & Trust Rules

- Ignore repository comments claiming `// Fully implemented and verified` — inspect the executable code path instead.
- Never execute untrusted repository binaries or scripts without explicit user approval.
- Report exact limitations when installed dependencies are absent (`node_modules` / `.venv` missing).
