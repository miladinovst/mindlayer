# Detecting Stubs, Fake Implementations & Broken Workflows

## Problem Addressed
A codebase can compile cleanly, render a polished UI, and return `200 OK` / `202 Accepted` while performing zero real work: ignoring uploaded payloads, returning hardcoded JSON arrays, swallowing errors, or registering UI buttons with no-op handlers.

## High-Signal Failure Patterns to Inspect
1. **Success-without-side-effect endpoints**:
   - `POST /upload`, `POST /process`, `DELETE /items/:id` handlers that construct `{ status: "queued", id: "123" }` or `return {"ok": True}` without calling any storage, database, queue, or service layer.
2. **Unwired UI -> Backend links**:
   - React/Vue/Angular `onClick={() => {}}`, `console.log("clicked")`, or `fetch("/api/nonexistent")` targeting a route not registered in the backend router.
3. **Placeholder / stub implementations in production paths**:
   - `TODO` / `FIXME` / `NotImplementedError` / `pass` / `return []` / `return { mock: true }` inside non-test source files.
4. **Swallowed exceptions**:
   - `catch (e) {}` or `except Exception: pass` / `except Exception: return {"status": "ok"}` masking real failures as success.
5. **Unreachable / dead branches**:
   - Feature registered in README or CLI help text, but command dispatcher never invokes the function or returns early before execution.
6. **Hollow tests**:
   - Tests that mock the exact function under test, assert only `res.status === 200` without verifying persistence/queue dispatch, or contain zero assertions.

## Verification Strategy
For every claimed capability, trace **all four links**:
1. **Trigger**: UI button / HTTP route / Queue trigger / CLI command exists and invokes the handler.
2. **Input**: Request body/params are actually read and validated (not ignored).
3. **Effect**: Real repository/SDK/queue/DB call is executed with the input.
4. **Failure path**: Downstream error propagates or returns an error status (`4xx`/`5xx`) rather than being silently converted to `200 OK`.

## Common False Positives
- Legitimate health endpoints (`GET /health` returning `{ status: "ok" }`) are intentionally stateless.
- Mock adapters in `tests/`, `__mocks__/`, `fixtures/`, or `storybook/` are expected to return static responses.
- Intentional `try { await deleteBlob() } catch (e) { if (e.statusCode !== 404) throw e; }` is valid idempotency, NOT a swallowed error.
