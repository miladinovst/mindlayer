# Causal Reasoning & Correlation-vs-Causation Protocol

## Problem Addressed
Post-incident investigations frequently jump to the nearest deployment ("we deployed at 14:00, errors started at 14:04, so PR #412 caused it") even when the true cause was a secret expiry, quota throttling, or an out-of-band Portal change.

## Rules for Separating Correlation from Causation
1. **Temporal Precedence Check**: A change cannot cause symptoms that began *before* the change took effect (normalize timezones to UTC first!).
2. **Mechanism Check**: Every candidate hypothesis must trace an exact technical mechanism from the change to the observed error code/stack trace.
3. **Counter-Evidence Check**: Actively look for facts that contradict the leading hypothesis (e.g., an untouched region also saw 403s -> points to global Entra/secret issue rather than a regional code deploy).
4. **Classification Discipline**:
   - `VERIFIED` Root Cause: Mechanism + exact timestamp alignment + direct error/code/config match + zero unresolved contradictions.
   - `INFERRED` Contributing Factor: Strong temporal and structural alignment, but one intermediate telemetry link is missing.
   - `UNVERIFIED` Hypothesis: Plausible, but lacks decisive evidence; specify the exact log/query required to confirm or falsify it.
   - `CONTRADICTED` Hypothesis: Disproved by timestamps, stack traces, or unaffected control cohorts.
