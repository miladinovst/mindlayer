#!/usr/bin/env python3
"""Deterministic Change-Review Skill Router for MindLayer.

Stdlib-only. Read-only. Path-traversal safe. No network calls.
Inspects a list of changed file paths (and optionally file content signals)
to determine exactly which MindLayer skills apply vs. which are NOT_APPLICABLE.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

STYLE_DOC_EXTS = {".css", ".scss", ".less", ".svg", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".md", ".txt"}
INFRA_EXTS = {".bicep", ".tf", ".tfvars"}
MIGRATION_RE = re.compile(r"(?:migrations?/|schema\.sql|\.sql$|prisma/schema)", re.IGNORECASE)
WORKFLOW_RE = re.compile(r"(?:\.github/workflows/|azure-pipelines|dockerfile|docker-compose|k8s/|helm/)", re.IGNORECASE)
AUTH_RE = re.compile(r"(?:auth|entra|msal|rbac|identity|oauth|token|graph|permission|role)", re.IGNORECASE)
AI_RE = re.compile(r"(?:prompt|agent|openai|foundry|rag|embed|chunk|vector|search|llm|tool|copilot)", re.IGNORECASE)
TENANT_RE = re.compile(r"(?:tenant|multitenant|multi-tenant|search|rag|cache|redis|cosmos|repo|store|query)", re.IGNORECASE)
INCIDENT_RE = re.compile(r"(?:incident|postmortem|trace|monitor|alert|logs?/|\.log$)", re.IGNORECASE)
COST_CONTENT_RE = re.compile(r"(?:embeddings|chat\.completions|AzureOpenAI|for\s*\(|while\s*\(|retry|requestUnits|throughput|maxReplicas|searchClient)", re.IGNORECASE)
DESTRUCTIVE_SQL_RE = re.compile(r"(?:DROP\s+COLUMN|DROP\s+TABLE|ALTER\s+TABLE|TRUNCATE|RENAME\s+COLUMN)", re.IGNORECASE)


def route_files(changed_files: list[str], repo_root: Path | None = None) -> dict[str, Any]:
    routed: dict[str, list[str]] = {}

    def add(skill: str, reason: str) -> None:
        routed.setdefault(skill, [])
        if reason not in routed[skill]:
            routed[skill].append(reason)

    non_trivial_files = []
    for raw in changed_files:
        norm = raw.replace("\\", "/")
        p = Path(norm)
        ext = p.suffix.lower()
        name_l = p.name.lower()

        if ext in STYLE_DOC_EXTS and not WORKFLOW_RE.search(norm) and not INCIDENT_RE.search(norm):
            continue
        non_trivial_files.append(norm)

        content = ""
        if repo_root is not None:
            try:
                resolved = (repo_root.resolve() / norm).resolve()
                resolved.relative_to(repo_root.resolve())
                if resolved.exists() and resolved.is_file() and resolved.stat().st_size < 256_000:
                    content = resolved.read_text(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                content = ""

        if ext in INFRA_EXTS or WORKFLOW_RE.search(norm) or "config" in name_l or "settings" in name_l or "env" in name_l:
            add("cloud-contracts", f"Config/IaC/CI file modified: {norm}")
            add("deployment-proof", f"Deployment surface modified: {norm}")
            add("blast-radius", f"Infrastructure or config surface modified: {norm}")

        if MIGRATION_RE.search(norm) or DESTRUCTIVE_SQL_RE.search(content):
            add("rollback-plan", f"Database or schema migration modified: {norm}")
            add("blast-radius", f"Schema change may affect downstream readers: {norm}")
            add("deployment-proof", f"Migration ordering and backup prerequisites required: {norm}")

        if AUTH_RE.search(norm) or re.search(r"DefaultAzureCredential|roleAssignments|ManagedIdentity|validateJwt|msal", content):
            add("identity-trace", f"Authentication or RBAC surface modified: {norm}")
            add("cloud-contracts", f"Identity/RBAC contract modified: {norm}")

        if TENANT_RE.search(norm) or re.search(r"\btenantId\b|\btenant_id\b", content):
            add("tenant-isolation", f"Data/search/tenant surface modified: {norm}")

        if AI_RE.search(norm) or re.search(r"systemPrompt|system_prompt|AzureOpenAI|SearchClient|embeddings|tool_choice", content):
            add("ai-regression", f"AI/RAG/prompt/model surface modified: {norm}")
            add("cost-impact", f"AI model or retrieval consumption surface modified: {norm}")

        if COST_CONTENT_RE.search(content):
            add("cost-impact", f"Consumption/scaling pattern detected in: {norm}")

        if INCIDENT_RE.search(norm):
            add("incident-replay", f"Incident/log artifact provided: {norm}")

        if ext in {".ts", ".tsx", ".js", ".jsx", ".py", ".cs"} and "test" not in name_l:
            add("blast-radius", f"Application source modified: {norm}")
            add("implementation-proof", f"Executable application code modified: {norm}")

    all_specialized = [
        "blast-radius", "cloud-contracts", "identity-trace", "tenant-isolation",
        "ai-regression", "implementation-proof", "deployment-proof",
        "cost-impact", "incident-replay", "rollback-plan", "system-memory",
    ]
    if repo_root is not None and (repo_root / ".mindlayer").exists():
        add("system-memory", "Existing .mindlayer/ architectural memory detected")

    skipped = [s for s in all_specialized if s not in routed]
    return {
        "skill": "change-review",
        "changedFileCount": len(changed_files),
        "nonTrivialFileCount": len(non_trivial_files),
        "triviallySafeOnly": len(non_trivial_files) == 0,
        "routedSkills": [{"skill": k, "reasons": v} for k, v in routed.items()],
        "notApplicableSkills": skipped,
    }


def git_changed_files(repo: Path, base: str) -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(repo), "diff", "--name-only", base],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return []
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MindLayer Change Review Router")
    parser.add_argument("--repo", type=Path, default=None)
    parser.add_argument("--files", nargs="*", default=[])
    parser.add_argument("--diff-base", default=None)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    files = list(args.files)
    if args.diff_base and args.repo:
        files.extend(git_changed_files(args.repo, args.diff_base))

    res = route_files(files, args.repo)
    if args.as_json:
        print(json.dumps(res, indent=2))
    else:
        print(f"MindLayer Change Review Router | files={res['changedFileCount']} (non-trivial={res['nonTrivialFileCount']})")
        if res["triviallySafeOnly"]:
            print("Only styling/documentation files changed; specialized cloud/security checks are NOT_APPLICABLE.")
        for item in res["routedSkills"]:
            print(f"  [ROUTE] {item['skill']:<22} <- {item['reasons'][0]}")
        print(f"  [SKIP]  {', '.join(res['notApplicableSkills'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
