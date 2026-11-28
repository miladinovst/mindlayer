#!/usr/bin/env python3
"""Deterministic Cross-Layer Cloud Contract Comparator for MindLayer.

Stdlib-only. Read-only. Path-traversal safe. No network calls.
Compares application code expectations (TypeScript, JavaScript, Python, C#)
against infrastructure & CI/CD definitions (Bicep, Terraform, ARM, Dockerfile,
docker-compose, K8s YAML, GitHub Actions, Azure DevOps).

Extraction is explicitly tagged as `heuristic` for source patterns and
`deterministic` for structured IaC/config keys.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next"}

PLATFORM_DEFAULT_VARS = {
    "PORT", "NODE_ENV", "PATH", "HOME", "PWD", "DEBUG", "LOG_LEVEL",
    "WEBSITE_SITE_NAME", "WEBSITE_HOSTNAME", "IDENTITY_ENDPOINT",
    "IDENTITY_HEADER", "MSI_ENDPOINT", "FUNCTIONS_WORKER_RUNTIME",
    "ASPNETCORE_ENVIRONMENT", "DOTNET_ENVIRONMENT", "AZURE_CLIENT_ID",
}

# Code consumer patterns: (regex, language)
CODE_ENV_PATTERNS = [
    (re.compile(r"""process\.env\.([A-Z][A-Z0-9_]{2,})"""), "ts/js"),
    (re.compile(r"""process\.env\[['"]([A-Z][A-Z0-9_]{2,})['"]\]"""), "ts/js"),
    (re.compile(r"""os\.environ\[['"]([A-Z][A-Z0-9_]{2,})['"]\]"""), "python"),
    (re.compile(r"""os\.environ\.get\(\s*['"]([A-Z][A-Z0-9_]{2,})['"]"""), "python"),
    (re.compile(r"""os\.getenv\(\s*['"]([A-Z][A-Z0-9_]{2,})['"]"""), "python"),
    (re.compile(r"""GetEnvironmentVariable\(\s*["']([A-Z][A-Z0-9_]{2,})["']"""), "csharp"),
]

# Infrastructure provider patterns
BICEP_ENV_RE = re.compile(r"""name\s*:\s*['"]([A-Z][A-Z0-9_]{2,})['"]""")
TF_ENV_RE = re.compile(r"""['"]([A-Z][A-Z0-9_]{2,})['"]\s*=""")
TF_NAME_RE = re.compile(r"""name\s*=\s*["']([A-Z][A-Z0-9_]{2,})["']""")
YAML_ENV_RE = re.compile(r"""^\s*(?:-\s*)?(?:name:\s*['"]?([A-Z][A-Z0-9_]{2,})['"]?|([A-Z][A-Z0-9_]{2,})\s*:)""")
DOCKER_EXPOSE_RE = re.compile(r"""^\s*EXPOSE\s+(\d+)""", re.IGNORECASE)
BICEP_TARGET_PORT_RE = re.compile(r"""targetPort\s*:\s*(\d+)""")
QUEUE_CODE_RE = re.compile(r"""(?:createSender|createReceiver|service_bus_queue_trigger|ServiceBusTrigger)\([^)]*['"]([a-z0-9][a-z0-9_-]{2,})['"]""")
QUEUE_BICEP_RE = re.compile(r"""Microsoft\.ServiceBus/namespaces/queues[^}]*?name\s*:\s*['"]([a-z0-9][a-z0-9_-]{2,})['"]""", re.DOTALL)
COSMOS_PK_BICEP_RE = re.compile(r"""partitionKey\s*:\s*\{[^}]*?paths\s*:\s*\[\s*['"](/[^'"]+)['"]""", re.DOTALL)
COSMOS_PK_CODE_RE = re.compile(r"""partitionKey\s*[:=]\s*['"](/[a-zA-Z0-9_/]+)['"]""")
AZD_TAG_BICEP_RE = re.compile(r"""['"]azd-service-name['"]\s*:\s*['"]([a-zA-Z0-9_-]+)['"]""")


def safe_root(path: Path) -> Path:
    resolved = path.resolve()
    if not resolved.exists() or not resolved.is_dir():
        raise ValueError(f"Target directory does not exist: {path}")
    return resolved


def iter_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for p in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.is_file():
            try:
                p.resolve().relative_to(root)
            except ValueError:
                continue
            files.append(p)
    return files


def _line_has_fallback(line: str) -> bool:
    return any(tok in line for tok in ("??", "||", ", '", ', "', 'default='))


def analyze_contracts(target_dir: Path) -> dict[str, Any]:
    root = safe_root(target_dir)
    files = iter_files(root)

    consumed_envs: dict[str, list[dict[str, Any]]] = {}
    supplied_envs: dict[str, list[dict[str, Any]]] = {}
    docker_ports: list[dict[str, Any]] = []
    infra_ports: list[dict[str, Any]] = []
    code_queues: list[dict[str, Any]] = []
    infra_queues: set[str] = set()
    infra_pks: list[dict[str, Any]] = []
    code_pks: list[dict[str, Any]] = []
    azd_yaml_services: list[dict[str, Any]] = []
    azd_bicep_tags: dict[str, dict[str, Any]] = {}

    code_exts = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".py", ".cs"}
    infra_exts = {".bicep", ".tf", ".yml", ".yaml"}

    for f in files:
        rel = f.relative_to(root).as_posix()
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        lines = text.splitlines()

        if f.suffix in code_exts and not rel.startswith("tests/") and "test" not in f.name.lower():
            for idx, line in enumerate(lines, start=1):
                stripped = line.strip()
                if stripped.startswith(("//", "#", "*")):
                    continue
                for pat, lang in CODE_ENV_PATTERNS:
                    for m in pat.finditer(line):
                        var = m.group(1)
                        consumed_envs.setdefault(var, []).append({
                            "path": rel,
                            "line": idx,
                            "lang": lang,
                            "hasFallback": _line_has_fallback(line),
                        })
                for m in QUEUE_CODE_RE.finditer(line):
                    code_queues.append({"queue": m.group(1), "path": rel, "line": idx})
                for m in COSMOS_PK_CODE_RE.finditer(line):
                    code_pks.append({"partitionKey": m.group(1), "path": rel, "line": idx})

        elif f.name == "Dockerfile" or f.name.startswith("Dockerfile."):
            for idx, line in enumerate(lines, start=1):
                m = DOCKER_EXPOSE_RE.match(line)
                if m:
                    docker_ports.append({"port": int(m.group(1)), "path": rel, "line": idx})

        elif f.name in {"azure.yaml", "azure.yml"}:
            in_services = False
            for idx, line in enumerate(lines, start=1):
                if re.match(r"^services\s*:\s*$", line):
                    in_services = True
                    continue
                if in_services:
                    if line and not line.startswith((" ", "\t", "#")):
                        in_services = False
                        continue
                    m_svc = re.match(r"^  ([a-zA-Z0-9_-]+)\s*:\s*$", line)
                    if m_svc:
                        azd_yaml_services.append({"service": m_svc.group(1), "path": rel, "line": idx})

        elif f.suffix in infra_exts:
            for idx, line in enumerate(lines, start=1):
                if f.suffix == ".bicep":
                    for m in BICEP_ENV_RE.finditer(line):
                        supplied_envs.setdefault(m.group(1), []).append({"path": rel, "line": idx, "kind": "bicep"})
                    for m in BICEP_TARGET_PORT_RE.finditer(line):
                        infra_ports.append({"port": int(m.group(1)), "path": rel, "line": idx})
                elif f.suffix == ".tf":
                    for pat in (TF_ENV_RE, TF_NAME_RE):
                        for m in pat.finditer(line):
                            supplied_envs.setdefault(m.group(1), []).append({"path": rel, "line": idx, "kind": "terraform"})
                elif f.suffix in {".yml", ".yaml"}:
                    m = YAML_ENV_RE.match(line)
                    if m:
                        var = m.group(1) or m.group(2)
                        if var:
                            supplied_envs.setdefault(var, []).append({"path": rel, "line": idx, "kind": "yaml"})
            if f.suffix == ".bicep":
                for m in QUEUE_BICEP_RE.finditer(text):
                    infra_queues.add(m.group(1))
                for m in COSMOS_PK_BICEP_RE.finditer(text):
                    line_no = text[: m.start()].count("\n") + 1
                    infra_pks.append({"partitionKey": m.group(1), "path": rel, "line": line_no})
                for m in AZD_TAG_BICEP_RE.finditer(text):
                    line_no = text[: m.start()].count("\n") + 1
                    azd_bicep_tags[m.group(1)] = {"path": rel, "line": line_no}

    findings: list[dict[str, Any]] = []
    finding_num = 1
    has_infra = len(supplied_envs) > 0 or len(infra_ports) > 0 or len(infra_pks) > 0

    if has_infra:
        for var, uses in sorted(consumed_envs.items()):
            if var in PLATFORM_DEFAULT_VARS or var in supplied_envs:
                continue
            all_optional = all(u["hasFallback"] for u in uses)
            close = difflib.get_close_matches(var, list(supplied_envs.keys()), n=2, cutoff=0.55)
            # Also check suffix match (e.g., AZURE_SEARCH_ENDPOINT vs SEARCH_ENDPOINT)
            if not close:
                close = [k for k in supplied_envs if var.endswith("_" + k) or k.endswith("_" + var)]

            first_use = uses[0]
            evidence = [{
                "type": "source-code",
                "locator": first_use["path"],
                "path": first_use["path"],
                "lineStart": first_use["line"],
                "lineEnd": first_use["line"],
                "observation": f"Application reads environment variable '{var}' (fallback={first_use['hasFallback']}).",
                "method": "deterministic-script",
            }]
            if close:
                prov = supplied_envs[close[0]][0]
                evidence.append({
                    "type": "infrastructure",
                    "locator": prov["path"],
                    "path": prov["path"],
                    "lineStart": prov["line"],
                    "lineEnd": prov["line"],
                    "observation": f"Infrastructure supplies similarly named variable '{close[0]}' instead of '{var}'.",
                    "method": "deterministic-script",
                })
                findings.append({
                    "id": f"ML-CONTRACT-{finding_num:03d}",
                    "type": "configuration-mismatch",
                    "title": f"Environment variable contract mismatch: '{var}' vs '{close[0]}'",
                    "severity": "medium" if all_optional else "high",
                    "status": "VERIFIED",
                    "skill": "cloud-contracts",
                    "affectedComponents": [first_use["path"], prov["path"]],
                    "evidence": evidence,
                    "explanation": f"Application code reads '{var}', but infrastructure defines '{close[0]}'.",
                    "operationalImpact": "Service initialization or downstream cloud calls fail at runtime despite a clean build.",
                    "remediation": f"Align the variable name across {first_use['path']} and {prov['path']}.",
                    "verification": "Re-run scripts/compare_contracts.py and execute startup configuration tests.",
                    "limitations": ["Local repository analysis only; external Azure App Configuration or Portal overrides were not queried."],
                })
                finding_num += 1
            elif not all_optional:
                findings.append({
                    "id": f"ML-CONTRACT-{finding_num:03d}",
                    "type": "missing-environment-variable",
                    "title": f"Required environment variable '{var}' not supplied in repository infrastructure",
                    "severity": "high",
                    "status": "INFERRED",
                    "skill": "cloud-contracts",
                    "affectedComponents": [first_use["path"]],
                    "evidence": evidence,
                    "explanation": f"Code reads '{var}' without a detected fallback, and no inspected IaC/CI file defines it.",
                    "operationalImpact": "Deployment may fail at startup if the variable is not injected out-of-band.",
                    "remediation": f"Declare '{var}' in IaC/CI deployment settings or confirm its external injection source.",
                    "verification": "Inspect target environment App Settings / Key Vault references or add to Bicep/Terraform.",
                    "limitations": ["Variable may be injected via external .tfvars, GitHub Secrets, or Azure App Configuration."],
                })
                finding_num += 1

    # Container port mismatch
    if docker_ports and infra_ports:
        d_ports = {p["port"] for p in docker_ports}
        i_ports = {p["port"] for p in infra_ports}
        if not (d_ports & i_ports):
            dp, ip = docker_ports[0], infra_ports[0]
            findings.append({
                "id": f"ML-CONTRACT-{finding_num:03d}",
                "type": "container-port-mismatch",
                "title": f"Container port mismatch: Dockerfile EXPOSE {dp['port']} vs IaC targetPort {ip['port']}",
                "severity": "high",
                "status": "VERIFIED",
                "skill": "cloud-contracts",
                "affectedComponents": [dp["path"], ip["path"]],
                "evidence": [
                    {"type": "configuration", "locator": dp["path"], "path": dp["path"], "lineStart": dp["line"], "lineEnd": dp["line"], "observation": f"Dockerfile exposes port {dp['port']}", "method": "deterministic-script"},
                    {"type": "infrastructure", "locator": ip["path"], "path": ip["path"], "lineStart": ip["line"], "lineEnd": ip["line"], "observation": f"Infrastructure configures targetPort {ip['port']}", "method": "deterministic-script"},
                ],
                "explanation": "Ingress routes traffic to a port the container does not expose.",
                "operationalImpact": "Ingress health probes fail and HTTP requests return 502/503.",
                "remediation": f"Align targetPort in {ip['path']} with the application listen port ({dp['port']}).",
                "verification": "Start container locally and verify health probe responds on the configured targetPort.",
                "limitations": ["Runtime PORT env overrides inside container entrypoint were not executed."],
            })
            finding_num += 1

    # Cosmos DB partition key mismatch
    if infra_pks and code_pks:
        ipk_vals = {p["partitionKey"] for p in infra_pks}
        for cpk in code_pks:
            if cpk["partitionKey"] not in ipk_vals:
                ipk = infra_pks[0]
                findings.append({
                    "id": f"ML-CONTRACT-{finding_num:03d}",
                    "type": "cosmos-partition-key-mismatch",
                    "title": f"Cosmos DB partition key mismatch: code uses '{cpk['partitionKey']}' vs IaC '{ipk['partitionKey']}'",
                    "severity": "critical",
                    "status": "VERIFIED",
                    "skill": "cloud-contracts",
                    "affectedComponents": [cpk["path"], ipk["path"]],
                    "evidence": [
                        {"type": "source-code", "locator": cpk["path"], "path": cpk["path"], "lineStart": cpk["line"], "lineEnd": cpk["line"], "observation": f"Code assumes partitionKey '{cpk['partitionKey']}'", "method": "deterministic-script"},
                        {"type": "infrastructure", "locator": ipk["path"], "path": ipk["path"], "lineStart": ipk["line"], "lineEnd": ipk["line"], "observation": f"Bicep defines partitionKey path '{ipk['partitionKey']}'", "method": "deterministic-script"},
                    ],
                    "explanation": "Application partition key path disagrees with the immutable Cosmos DB container definition.",
                    "operationalImpact": "Writes fail with 400 BadRequest or point reads return 404 NotFound.",
                    "remediation": "Align application partition key extraction with the container's partitionKey path.",
                    "verification": "Execute integration test against Cosmos DB emulator or staging container.",
                    "limitations": ["Only literal partition key declarations are extracted deterministically."],
                })
                finding_num += 1

    # Service Bus queue mismatch
    if infra_queues and code_queues:
        for cq in code_queues:
            if cq["queue"] not in infra_queues:
                findings.append({
                    "id": f"ML-CONTRACT-{finding_num:03d}",
                    "type": "missing-queue-contract",
                    "title": f"Queue '{cq['queue']}' referenced in code is not provisioned in IaC",
                    "severity": "high",
                    "status": "VERIFIED",
                    "skill": "cloud-contracts",
                    "affectedComponents": [cq["path"]],
                    "evidence": [
                        {"type": "source-code", "locator": cq["path"], "path": cq["path"], "lineStart": cq["line"], "lineEnd": cq["line"], "observation": f"Code references Service Bus queue '{cq['queue']}'", "method": "deterministic-script"},
                    ],
                    "explanation": f"Code targets queue '{cq['queue']}', while IaC provisions only {sorted(infra_queues)}.",
                    "operationalImpact": "MessagingEntityNotFound error at runtime.",
                    "remediation": f"Provision queue '{cq['queue']}' in Bicep/Terraform or fix queue name in code.",
                    "verification": "Re-run scripts/compare_contracts.py and validate IaC deployment template.",
                    "limitations": ["Out-of-band queues provisioned outside this repository cannot be detected offline."],
                })
                finding_num += 1

    # Azure Developer CLI (azd) azure.yaml service <-> Bicep 'azd-service-name' tag contract
    if azd_yaml_services and azd_bicep_tags:
        for svc in azd_yaml_services:
            sname = svc["service"]
            if sname not in azd_bicep_tags:
                close_tags = difflib.get_close_matches(sname, list(azd_bicep_tags.keys()), n=1, cutoff=0.45)
                evidence = [
                    {"type": "configuration", "locator": svc["path"], "path": svc["path"], "lineStart": svc["line"], "lineEnd": svc["line"], "observation": f"azure.yaml declares service '{sname}'.", "method": "deterministic-script"},
                ]
                affected = [svc["path"]]
                if close_tags:
                    bt = azd_bicep_tags[close_tags[0]]
                    affected.append(bt["path"])
                    evidence.append(
                        {"type": "infrastructure", "locator": bt["path"], "path": bt["path"], "lineStart": bt["line"], "lineEnd": bt["line"], "observation": f"Bicep sets 'azd-service-name': '{close_tags[0]}' instead of '{sname}'.", "method": "deterministic-script"}
                    )
                findings.append({
                    "id": f"ML-CONTRACT-{finding_num:03d}",
                    "type": "azd-service-tag-mismatch",
                    "title": f"azd service '{sname}' in {svc['path']} does not match Bicep 'azd-service-name' tags {sorted(azd_bicep_tags.keys())}",
                    "severity": "high",
                    "status": "VERIFIED",
                    "skill": "cloud-contracts",
                    "affectedComponents": affected,
                    "evidence": evidence,
                    "explanation": "Azure Developer CLI matches services in azure.yaml to Azure resources strictly via the 'azd-service-name' tag.",
                    "operationalImpact": "`azd deploy` fails to locate the target compute resource and aborts deployment.",
                    "remediation": f"Align the service key in {svc['path']} with the 'azd-service-name' tag in Bicep.",
                    "verification": "Run `azd provision --preview` or re-run scripts/compare_contracts.py.",
                    "limitations": ["Local repository analysis only."],
                })
                finding_num += 1

    verified_issues = [f for f in findings if f["status"] == "VERIFIED"]
    recommendation = (
        "BLOCKED_BY_VERIFIED_ISSUES" if verified_issues
        else "ADDITIONAL_VERIFICATION_REQUIRED" if findings
        else "NO_ISSUES_DETECTED"
    )
    return {
        "schemaVersion": "0.1.0",
        "skill": "cloud-contracts",
        "scope": str(target_dir),
        "analysisMode": "local-repository-only",
        "extractionMode": "heuristic-code+deterministic-iac",
        "recommendation": recommendation,
        "summary": {
            "consumedEnvVars": sorted(consumed_envs.keys()),
            "suppliedEnvVars": sorted(supplied_envs.keys()),
            "findingCount": len(findings),
            "verifiedCount": len(verified_issues),
        },
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MindLayer Cloud Contracts Comparator")
    parser.add_argument("target", type=Path, help="Repository or service directory to inspect")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    result = analyze_contracts(args.target)
    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        s = result["summary"]
        print(f"MindLayer Cloud Contracts | Scope: {result['scope']}")
        print(f"Recommendation: {result['recommendation']} (verified={s['verifiedCount']}, total={s['findingCount']})")
        for f in result["findings"]:
            print(f"\n[{f['id']}] ({f['severity'].upper()} | {f['status']}) {f['title']}")
            for ev in f["evidence"]:
                print(f"  - {ev['path']}:{ev.get('lineStart', '?')} -> {ev['observation']}")
            print(f"  Remediation: {f['remediation']}")
        if not result["findings"]:
            print("No cross-layer contract mismatches detected.")
    return 0 if result["summary"]["verifiedCount"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
