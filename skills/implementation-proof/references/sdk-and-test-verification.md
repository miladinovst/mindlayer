# SDK Import, Method & Test Quality Verification

## Problem Addressed
Code frequently imports packages omitted from `package.json`/`requirements.txt`/`*.csproj`, calls nonexistent or deprecated Azure SDK methods (e.g., mixing Azure OpenAI v3 vs v4 JS SDK or `azure-search-documents` v11 sync vs async methods), or passes tests that assert nothing meaningful.

## Files & Evidence to Inspect
- **Dependency manifests**: `package.json`, `package-lock.json`, `pyproject.toml`, `requirements.txt`, `*.csproj`
- **Installed type definitions (when present locally)**: `node_modules/@azure/*/types/*.d.ts`, `.venv/lib/*/site-packages/azure/*`
- **Test files**: `*.test.ts`, `*.spec.ts`, `test_*.py`, `*Tests.cs`

## Verification Strategy
1. **Import-to-manifest check**: Every third-party import in production code must appear in `dependencies` (not only `devDependencies` for runtime code).
2. **SDK signature check**: Verify method names and parameter shapes against installed `.d.ts` / `.pyi` / source files when available; otherwise verify against official SDK documentation and note `UNVERIFIED` if offline without installed packages.
3. **Test meaning check**:
   - Does the test assert the **side effect** (DB row created, queue message sent, search filter applied)?
   - Would the test **fail** if the core production call were deleted and replaced with `return { ok: true }`?

## Microsoft Azure SDK Common Mismatches
- `@azure/search-documents` uses `searchClient.search(searchText, options)` — not `searchClient.query(...)`.
- `@azure/service-bus` uses `sender.sendMessages(...)` — not `sender.publish(...)`.
- `openai` JS/Python v4+ / v1+ uses `client.chat.completions.create(...)` — not legacy `createChatCompletion(...)`.
- `azure-identity` `DefaultAzureCredential` in Python async clients must be imported from `azure.identity.aio`, not sync `azure.identity`.
