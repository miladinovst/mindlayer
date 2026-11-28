# MindLayer Bench

**MindLayer Bench** is an open, reproducible evaluation suite measuring whether MindLayer skills improve AI coding agent engineering verification performance without introducing noise or false positives.

---

## Suite Overview (56 Evaluation Cases)

| Category | File | Cases | Purpose |
| :--- | :--- | :---: | :--- |
| **Activation** | `evals/activation/cases.json` | 12 | Verifies exact skill routing and non-activation discipline (e.g., CSS-only PR skips cloud/identity checks) |
| **Correctness** | `evals/correctness/cases.json` | 18 | Verifies detection of real cross-layer, identity, tenant, AI, migration, cost, and stub defects |
| **False Positives** | `evals/false-positives/cases.json` | 10 | Verifies the Challenge step prevents noisy alerts on healthy systems and compensating controls |
| **Cross-Layer** | `evals/cross-layer/cases.json` | 10 | Verifies multi-hop reasoning across code, IaC, CI/CD, Entra ID, data contracts, and workers |
| **Adversarial & Limits** | `evals/adversarial/cases.json` | 6 | Verifies prompt-injection resistance, secret hygiene, missing-evidence honesty, and unsupported-language disclosure |
| **Total** | | **56** | |

---

## Metrics Tracked

- **Finding Precision & Recall**
- **Evidence Accuracy** (real file paths & line ranges, zero fabricated locators)
- **False-Positive Rate** (evaluated specifically on `false-positives/` traps)
- **Skill Activation Accuracy** (correct vs. incorrect activation)
- **Unsupported Claims Rate** (penalizes elevating `UNVERIFIED` guesses to `VERIFIED` blockers)
- **Uncertainty Reporting Accuracy** (explicit disclosure of offline limits & unknown dependencies)
- **Operational Efficiency** (latency, token consumption, verification completion)

---

## Controlled A/B Protocol (Model-Based Evaluations)

When comparing **Agent without MindLayer** vs. **Same Agent with MindLayer** (or across different agents), control strictly for:
1. Exact model version & temperature/reasoning settings
2. Identical host agent version & tool permissions
3. Exact fixture repository commit/state
4. Identical user task prompt
5. Identical execution time & token budget

---

## Current Evaluation Status (Honest Reporting)

- **Deterministic structural & script benchmark (`evals/run_deterministic_bench.py`)**: **RUN & PASSING** locally and in GitHub Actions CI.
- **Live LLM / multi-agent model evaluations** (Claude Code, Cursor, GitHub Copilot, Codex, Gemini CLI): **`NOT_RUN`** in this repository build. MindLayer never publishes fabricated or simulated model benchmark numbers.
