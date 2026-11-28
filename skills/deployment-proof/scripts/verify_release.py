#!/usr/bin/env python3
"""Deterministic Release-Readiness Preflight Verifier for MindLayer.

Stdlib-only. Read-only. Path-traversal safe. No network calls.
Inspects repository artifacts for deployment prerequisites:
- Presence of tests, IaC, CI/CD pipelines, health probe alignment, observability config
- Secret references in IaC without corresponding secret declarations
- Destructive migrations requiring backup & rollout ordering
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
HEALTH_ROUTE_RE = re.compile(r"""['"](/healthz?|/readyz?|/livez?)['"]""", re.IGNORECASE)
PROBE_PATH_RE = re.compile(r"""path\s*:\s*['"](/[^'"]+)['"]""")
SECRET_REF_RE = re.compile(r"""secretRef\s*:\s*['"]([a-z0-9-]+)['"]""")
SECRET_DECL_RE = re.compile(r"""secrets\s*:\s*\[(.*?)\]""", re.DOTALL)
SECRET_NAME_RE = re.compile(r"""name\s*:\s*['"]([a-z0-9-]+)['"]""")
APP_INSIGHTS_RE = re.compile(r"""APPLICATIONINSIGHTS_CONNECTION_STRING|opentelemetry|@azure/monitor-opentelemetry""", re.IGNORECASE)


def verify_release(target_dir: Path) -> dict[str, Any]:
    root = target_dir.resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Target directory not found: {target_dir}")

    has_tests = False
    has_iac = False
    has_ci = False
    has_observability = False
    has_migrations = False
    code_health_routes: set[str] = set()
    iac_probe_paths: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    verified_prereqs: list[str] = []
    missing_evidence: list[str] = []
    fnum = 1

    for f in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in f.parts) or not f.is_file():
            continue
        f.resolve().relative_to(root)
        rel = f.relative_to(root).as_posix()
        text = f.read_text(encoding="utf-8", errors="replace")

        if "test" in rel.lower() or "spec" in rel.lower():
            has_tests = True
        if f.suffix in {".bicep", ".tf"}:
            has_iac = True
        if ".github/workflows/" in rel or "azure-pipelines" in rel.lower():
            has_ci = True
        if f.suffix == ".sql" or "migration" in rel.lower():
            has_migrations = True
        if APP_INSIGHTS_RE.search(text):
            has_observability = True

        if f.suffix in {".ts", ".js", ".py", ".cs"} and "test" not in rel.lower():
            for m in HEALTH_ROUTE_RE.finditer(text):
                code_health_routes.add(m.group(1).lower())

        if f.suffix == ".bicep":
            for idx, line in enumerate(text.splitlines(), start=1):
                mp = PROBE_PATH_RE.search(line)
                if mp and ("health" in mp.group(1).lower() or "ready" in mp.group(1).lower() or "live" in mp.group(1).lower()):
                    iac_probe_paths.append({"path": rel, "line": idx, "probe": mp.group(1).lower()})

            # Check Container Apps secretRef -> declared secrets
            declared_secrets: set[str] = set()
            for sm in SECRET_DECL_RE.finditer(text):
                for nm in SECRET_NAME_RE.finditer(sm.group(1)):
                    declared_secrets.add(nm.group(1))
            for idx, line in enumerate(text.splitlines(), start=1):
                sr = SECRET_REF_RE.search(line)
                if sr and sr.group(1) not in declared_secrets:
                    findings.append({
                        "id": f"ML-DEPLOY-{fnum:03d}",
                        "type": "undeclared-secret-reference",
                        "title": f"Container secretRef '{sr.group(1)}' is not declared in configuration.secrets",
                        "severity": "critical",
                        "status": "VERIFIED",
                        "skill": "deployment-proof",
                        "affectedComponents": [rel],
                        "evidence": [{
                            "type": "infrastructure",
                            "locator": rel,
                            "path": rel,
                            "lineStart": idx,
                            "lineEnd": idx,
                            "observation": f"References secretRef '{sr.group(1)}', but declared secrets are {sorted(declared_secrets)}.",
                            "method": "deterministic-script",
                        }],
                        "explanation": "Azure Container Apps rejects revision creation when an env var references an undeclared secretRef.",
                        "operationalImpact": "Deployment fails at ARM/Bicep provisioning time.",
                        "remediation": f"Declare '{sr.group(1)}' in properties.configuration.secrets (backed by Key Vault identity ref).",
                        "verification": "Run `az bicep build` and re-run scripts/verify_release.py.",
                        "limitations": ["Offline static check only."],
                    })
                    fnum += 1

    # Check health probe mismatch if both IaC probes and app routes exist
    if iac_probe_paths and code_health_routes:
        for pr in iac_probe_paths:
            if pr["probe"] not in code_health_routes:
                findings.append({
                    "id": f"ML-DEPLOY-{fnum:03d}",
                    "type": "health-probe-mismatch",
                    "title": f"IaC health probe '{pr['probe']}' does not match application routes {sorted(code_health_routes)}",
                    "severity": "high",
                    "status": "VERIFIED",
                    "skill": "deployment-proof",
                    "affectedComponents": [pr["path"]],
                    "evidence": [{
                        "type": "infrastructure",
                        "locator": pr["path"],
                        "path": pr["path"],
                        "lineStart": pr["line"],
                        "lineEnd": pr["line"],
                        "observation": f"Probe targets '{pr['probe']}', while code registers {sorted(code_health_routes)}.",
                        "method": "deterministic-script",
                    }],
                    "explanation": "Container readiness/liveness probe hits a non-existent route and receives HTTP 404.",
                    "operationalImpact": "New revision never becomes healthy and deployment rolls back or times out.",
                    "remediation": f"Align probe path in {pr['path']} with an unauthenticated HTTP 200 health route.",
                    "verification": "Start app locally and curl the exact probe path.",
                    "limitations": ["Dynamic route prefixes from APIM or reverse proxies are not evaluated."],
                })
                fnum += 1

    if has_tests:
        verified_prereqs.append("Repository contains automated test files (execution must still be verified).")
    else:
        missing_evidence.append("No automated test files detected in scope.")
    if has_iac:
        verified_prereqs.append("Infrastructure as Code definitions present in repository.")
    if has_ci:
        verified_prereqs.append("CI/CD workflow definition present in repository.")
    if has_observability:
        verified_prereqs.append("Application Insights / OpenTelemetry wiring detected.")
    else:
        missing_evidence.append("No Application Insights or OpenTelemetry configuration detected in scope.")
    if has_migrations:
        missing_evidence.append("Database migration files detected — verify backup & rollback plan before release.")
    missing_evidence.append("Live cloud resource state, Key Vault secret values, and runtime test execution were not run by this read-only static script.")

    verified_blockers = [f for f in findings if f["status"] == "VERIFIED" and f["severity"] in {"critical", "high"}]
    recommendation = (
        "BLOCKED_BY_VERIFIED_ISSUES" if verified_blockers
        else "ADDITIONAL_VERIFICATION_REQUIRED" if missing_evidence
        else "READY_FOR_REVIEW"
    )
    return {
        "schemaVersion": "0.1.0",
        "skill": "deployment-proof",
        "scope": str(target_dir),
        "analysisMode": "local-repository-only",
        "recommendation": recommendation,
        "verifiedPrerequisites": verified_prereqs,
        "missingEvidence": missing_evidence,
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MindLayer Deployment Proof Preflight")
    parser.add_argument("target", type=Path)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    res = verify_release(args.target)
    print(json.dumps(res, indent=2))
    return 0 if res["recommendation"] != "BLOCKED_BY_VERIFIED_ISSUES" else 2


if __name__ == "__main__":
    sys.exit(main())
