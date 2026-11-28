# Installation Guide

MindLayer follows the [Agent Skills open standard](https://agentskills.io/specification) so one canonical skill implementation works across every compatible AI coding agent.

---

## Option 1: One-Command Install via Skills CLI (Recommended)

Live-tested against `miladinovst/mindlayer` using `vercel-labs/skills` (`skills.sh`, verified 2026-11-28 — discovers all 12 skills cleanly):

### Install all 12 skills (interactive selection)

```bash
npx skills add miladinovst/mindlayer
```

### Install globally across all your projects

```bash
npx skills add -g miladinovst/mindlayer
```

### Install the flagship orchestrator only (`change-review`)

```bash
npx skills add miladinovst/mindlayer --skill change-review
```

### Install an individual specialized skill

```bash
npx skills add miladinovst/mindlayer --skill cloud-contracts
npx skills add miladinovst/mindlayer --skill blast-radius
npx skills add miladinovst/mindlayer --skill tenant-isolation
```

### Target a specific coding agent directly

```bash
npx skills add miladinovst/mindlayer --skill change-review -a claude-code
```

### Try a skill once without installing

```bash
npx skills use miladinovst/mindlayer@cloud-contracts --agent claude-code
```

---

## Option 2: Zero-Node One-Line Installers (macOS / Linux / Windows)

### macOS / Linux (`install.sh`)

```bash
# Install all 12 skills into current project (.agents/skills/)
curl -fsSL https://raw.githubusercontent.com/miladinovst/mindlayer/main/install.sh | sh

# Install globally for Claude Code
curl -fsSL https://raw.githubusercontent.com/miladinovst/mindlayer/main/install.sh | sh -s -- --global --agent claude

# Install only change-review for GitHub Copilot
curl -fsSL https://raw.githubusercontent.com/miladinovst/mindlayer/main/install.sh | sh -s -- --agent copilot --skill change-review
```

### Windows PowerShell (`install.ps1`)

```powershell
# Install all 12 skills into current project (.agents\skills\)
irm https://raw.githubusercontent.com/miladinovst/mindlayer/main/install.ps1 | iex
```

---

## Option 3: Manual Installation (Copy Skill Folders)

Because every directory inside `skills/` is **100% self-contained**, you can copy one or all folders directly into your agent's native skill discovery directory.

```bash
git clone https://github.com/miladinovst/mindlayer.git
```

Then copy `mindlayer/skills/<skill-name>` (or all folders inside `mindlayer/skills/*`) into your tool's directory:

| Coding Agent | Project-Local Skill Path | Global (User) Skill Path | Shared `.agents/skills/` Support |
| :--- | :--- | :--- | :--- |
| **Claude Code** | `.claude/skills/<skill-name>/` | `~/.claude/skills/<skill-name>/` | Via `npx skills` |
| **Cursor** | `.cursor/skills/<skill-name>/` | `~/.cursor/skills/<skill-name>/` | Yes (also reads `.agents/skills/` & `.claude/skills/`) |
| **GitHub Copilot** | `.github/skills/<skill-name>/` | `~/.copilot/skills/<skill-name>/` | Yes (also reads `.agents/skills/` & `.claude/skills/`) |
| **Gemini CLI** | `.gemini/skills/<skill-name>/` | `~/.gemini/skills/<skill-name>/` | Yes (also reads `.agents/skills/`) |
| **OpenAI Codex** | `.codex/skills/<skill-name>/` | `~/.codex/skills/<skill-name>/` | Yes (also reads `.agents/skills/`) |
| **OpenCode** | `.opencode/skills/<skill-name>/` | `~/.config/opencode/skills/<skill-name>/` | Yes (also reads `.agents/skills/` & `.claude/skills/`) |
| **Windsurf** | `.windsurf/skills/<skill-name>/` | `~/.codeium/windsurf/skills/<skill-name>/` | Check local version |

### Example: Universal Project Install (`.agents/skills/`)

```bash
mkdir -p .agents/skills
cp -r mindlayer/skills/* .agents/skills/
```

---

## Optional Runtime Prerequisites

- **No Python required** for core Markdown reasoning workflows — every skill operates purely through your host coding agent's native file reading and search tools.
- **Python 3.10+** (standard library only, zero `pip install`) unlocks MindLayer's deterministic verification scripts (`compare_contracts.py`, `etg.py`, `audit_tenant_isolation.py`, etc.).
- **Optional authorized Azure CLI (`az`) / Git (`git`)**: enhances `deployment-proof`, `cloud-contracts`, `blast-radius`, and `incident-replay` when explicitly authorized by the user.
