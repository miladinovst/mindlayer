# Skill Authoring Guide

Every MindLayer skill is an independently installable, evidence-driven engineering capability compliant with the [Agent Skills open standard](https://agentskills.io/specification).

---

## 1. Required Directory Layout

```text
skills/<skill-name>/
├── SKILL.md                  # 100–250 lines, valid YAML frontmatter, progressive disclosure
├── references/               # Focused domain protocols (never mirror vendor docs)
│   ├── <topic-a>.md
│   └── official-sources.md   # Verified URLs + check dates
├── assets/                   # Concise reusable report/output template
│   └── <report-template>.md
└── scripts/                  # Optional Python 3 stdlib deterministic helpers
    └── <tool>.py
```

---

## 2. Frontmatter Rules (`SKILL.md`)

```yaml
---
name: cloud-contracts
description: Detects and verifies mismatches between application code, Azure infrastructure, environment variables, identities, data contracts, and deployment configuration. Use before Azure deployments, when investigating configuration drift, or when reviewing infrastructure-related changes.
license: MIT
metadata:
  author: mindlayer
  version: "0.1.0"
---
```

- `name`: lowercase alphanumeric + hyphens (`^[a-z0-9]+(-[a-z0-9]+)*$`), <= 64 chars, must match directory name.
- `description`: action-oriented, states *what it does* and *when to trigger*, <= 1024 chars.
- **No parent-escaping links**: every link inside `SKILL.md` and `references/*.md` must resolve strictly inside `skills/<skill-name>/`.

---

## 3. Mandatory `SKILL.md` Sections

1. **Purpose & Scope**
2. **When to Activate / When NOT to Activate** (explicit non-activation boundaries prevent noisy triggers)
3. **8-Step MindLayer Protocol** (Discover → Understand → Map → Investigate → Verify → Challenge → Report → Revalidate)
4. **Progressive Disclosure Reference Map** (tell the agent *which* reference file to open *only when needed*)
5. **Deterministic Tooling Usage** (exact CLI command + fallback when Python is unavailable)
6. **Evidence, Security & False-Positive Rules**
7. **Output Format** (link to `assets/<template>.md`)

---

## 4. Reference File Standard

Every file under `references/` must answer:
- **Problem**: What exact failure mode does this cover?
- **Files & Evidence to Inspect**: Exact file types, symbols, keys, or resource definitions.
- **Verification Strategy**: Deterministic checks vs. semantic tracing.
- **Common False Positives**: What compensating controls or defaults look like bugs but aren't?
- **Microsoft / Cloud Constraints**: Concrete service limits, role GUIDs, or runtime semantics.
- **Remediation & Re-verification**: Minimal fix + proof command.
- **Official Sources**: Verified URLs + date checked.

---

## 5. Deterministic Script Requirements

- Python 3 standard library only (`json`, `re`, `pathlib`, `argparse`, `ast`, `hashlib`, `subprocess` only for read-only git inspection when safe).
- **Read-only by default** — never modify target repository files unless an explicit write flag is passed and authorized.
- **Path-traversal safe** — resolve and enforce that all inspected paths stay within the target root.
- **Zero hidden network calls and zero telemetry**.
- Support both `--json` and concise human-readable output.
- Explicitly label regex/heuristic extraction as `heuristic` when a full language AST/compiler is not invoked.
