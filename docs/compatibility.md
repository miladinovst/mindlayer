# Compatibility Matrix

MindLayer distinguishes strictly between **locally tested** behavior and **documentation-verified** compatibility. We never claim runtime verification that has not been executed.

> **Last verified**: 2026-11-28

---

## 1. AI Coding Agent Environments

| Environment | Discovery Standard | Support Level | Verification Status | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Claude Code** | `.claude/skills/<name>/SKILL.md` | Full spec (`SKILL.md`, `references/`, `scripts/`) | **Documentation-verified** | Frontmatter & progressive disclosure match `agentskills.io` + Anthropic docs. Live agent execution benchmark: *not yet run*. |
| **Cursor** | `.cursor/skills/` & `.agents/skills/` | Full spec | **Documentation-verified** | Cross-reads `.agents/skills/` and `.claude/skills/`. Live benchmark: *not yet run*. |
| **GitHub Copilot** | `.github/skills/` & `.agents/skills/` | Full spec | **Documentation-verified** | Supported in VS Code Copilot and Copilot CLI. Live benchmark: *not yet run*. |
| **Gemini CLI** | `.gemini/skills/` & `.agents/skills/` | Full spec | **Documentation-verified** | Matches native Gemini CLI skill discovery paths. Live benchmark: *not yet run*. |
| **OpenAI Codex** | `.codex/skills/` & `.agents/skills/` | Full spec | **Documentation-verified** | Standard `.agents/skills/` supported. Live benchmark: *not yet run*. |
| **OpenCode** | `.opencode/skills/` & `.agents/skills/` | Full spec | **Documentation-verified** | Cross-reads `.agents/skills/` and `.claude/skills/`. Live benchmark: *not yet run*. |
| **Windsurf** | `.windsurf/skills/<name>/SKILL.md` | Full spec | **Documentation-verified** | Standard `SKILL.md` folder layout. Live benchmark: *not yet run*. |
| **Legacy prompt-only chat UIs (no file/tool access)** | None | **Unsupported** | Verified unsupported | MindLayer requires filesystem inspection to verify real repository evidence. |

---

## 2. Deterministic Toolchain & Runtime Environments

| Component | Environment | Verification Status |
| :--- | :--- | :--- |
| Python deterministic scripts (`scripts/*.py`, `skills/*/scripts/*.py`) | Python 3.13.2 on Windows 11 | **Locally tested** (31 unit tests + 14 demo tests + MindLayer Bench) |
| Python deterministic scripts | Python 3.12 on Ubuntu (GitHub Actions) | **CI-verified passing** (`.github/workflows/validate.yml`) |
| Standalone skill packages | Isolated temp directory validation | **Locally tested** (`scripts/build_skill_packages.py --verify`) |
| `npx skills add miladinovst/mindlayer` CLI discovery | `vercel-labs/skills` CLI (`--list`) | **Locally tested live** against `github.com/miladinovst/mindlayer` (all 12 skills discovered) |
| Windows PowerShell installer (`install.ps1`) | PowerShell on Windows 11 | **Locally tested** into isolated temp directory |

---

## 3. Language & Ecosystem Analysis Depth

| Ecosystem / Language | Deterministic Script Depth | Agent-Guided Reference Depth | Known Limits |
| :--- | :--- | :--- | :--- |
| **TypeScript / JavaScript** | Regex/heuristic env var, SDK, route, and tenant-filter extraction (explicitly tagged `heuristic`) | Deep (Azure SDKs, Express/Fastify/Next.js, Cosmos DB, AI Search, OpenAI) | Dynamic metaprogramming & runtime DI containers require agent inspection or tests. |
| **Python** | Regex/AST-assisted env var, SDK, and AI pipeline surface diffing | Deep (FastAPI, Azure Functions, Azure AI Evaluation SDK, Foundry) | Dynamic `getattr`/monkey-patching requires runtime test verification. |
| **C# / .NET** | Config-key, `IConfiguration`, and Bicep/appsettings extraction | Deep (ASP.NET Core, EF Core query filters, Entra ID / Microsoft.Identity.Web) | Full Roslyn semantic binding is not bundled; rely on `dotnet build`/`dotnet test` when available. |
| **Bicep / ARM / Terraform / YAML** | Parameter, output, app-setting, RBAC role GUID, port, and queue/container extraction | Deep (Azure Container Apps, Functions, Cosmos DB, AI Search, Service Bus, Key Vault, GitHub Actions, Azure DevOps) | External remote Terraform modules or private Bicep registries cannot be resolved offline. |
| **AWS / GCP** | Schema-ready (`ecosystem: "aws" | "gcp"`) | Foundational extension hooks | Deep provider-specific references are planned in [docs/product-roadmap.md](product-roadmap.md). |
