---
name: incident-replay
description: Reconstructs production incidents from exported logs, Azure Monitor / Application Insights traces, Git history, deployment records, Resource Graph changes, and configuration snapshots — producing normalized timelines, causal vs. correlated hypotheses, supporting and contradictory evidence, verified root causes only when proven, and regression tests. Use for post-incident forensics and outage triage.
license: MIT
metadata:
  author: mindlayer
  version: "0.1.0"
---

# Incident Replay

**Mission**: Turn scattered outage logs, deployment timestamps, Git commits, and config snapshots into a rigorous, evidence-backed incident reconstruction that **separates temporal correlation from verified causation** and turns every incident into permanent regression prevention.

> **Operational Safety Rule**: Read-only forensic analysis only. Never execute arbitrary operational remediations or production commands automatically. Works fully offline on local exported artifacts without requiring live production access.

## When to Activate

- Asked to "investigate why production stopped working after yesterday's deployment", reconstruct an outage timeline, or perform root-cause analysis on exported logs/traces/git history
- Reviewing Application Insights exports, Azure Monitor alerts, deployment logs, or incident postmortems

## When NOT to Activate

- Proactive pre-deployment change review with no incident artifacts (use `change-review`, `blast-radius`, or `deployment-proof` instead)

---

## Core 8-Step Protocol

### 1. Discover
Gather all supplied local evidence artifacts:
- Application logs (`*.log`, `*.jsonl`, CSV/JSON Azure Monitor or Application Insights exports)
- Git commits & deployment timestamps
- Configuration snapshots, IaC diffs, and Azure Resource Graph change exports (when supplied)
- Redact any raw tokens/secrets before quoting log lines!

### 2. Understand
Normalize all timestamps to **UTC (ISO-8601)** and pin down:
- Exact first symptom timestamp (`T0`)
- Exact deployment/config change timestamps relative to `T0`
- Blast radius (affected endpoints, tenants, regions, error codes)

### 3. Map
Build the chronological timeline linking **Changes -> Metric/Trace Shifts -> User-Visible Symptoms -> Recovery Actions**.

### 4. Investigate (Progressive Disclosure)
Read **only** the relevant reference guides:
- Correlation vs. causation & hypothesis testing → [references/causal-reasoning-protocol.md](references/causal-reasoning-protocol.md)
- Azure Monitor, Application Insights & Resource Graph exports → [references/azure-forensic-signals.md](references/azure-forensic-signals.md)
- Official verified sources → [references/official-sources.md](references/official-sources.md)

### 5. Verify
Run the deterministic timeline normalizer when Python 3 is available:

```bash
python scripts/build_timeline.py <incident-artifacts-dir>
python scripts/build_timeline.py <incident-artifacts-dir> --json
```

For every causal hypothesis, list **both** supporting evidence AND contradictory evidence. Declare a **Verified Root Cause** *only* when the mechanism directly explains the symptom, timing, and error signature without unresolved contradictions.

### 6. Challenge
Explicitly test alternative explanations:
- Could an upstream Azure service degradation, expired certificate/secret, quota exhaustion (HTTP 429), or DNS/firewall rule explain the errors better than the recent Git commit?
- Did errors actually start *before* the deployment finished (disproving deploy causation)?

### 7. Report
Use [assets/incident-replay-report.md](assets/incident-replay-report.md). Include:
- Normalized UTC timeline
- Observed symptoms & relevant changes
- Ranked hypotheses with supporting vs. contradictory evidence
- Verified root cause (or explicit `ROOT_CAUSE_UNVERIFIED` + missing information needed)
- Concrete corrective actions & **regression prevention test**

### 8. Revalidate
When authorized to implement the regression test or fix: reproduce the incident condition locally in a synthetic test, verify the fix prevents recurrence, and optionally record the verified lesson into `.mindlayer/` via `system-memory`.
