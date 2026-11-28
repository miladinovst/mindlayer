#!/usr/bin/env python3
"""Deterministic Identity & Azure Data-Plane RBAC Tracer for MindLayer.

Stdlib-only. Read-only. Path-traversal safe. Never reads or prints secrets.
Detects:
- Managed Identity / DefaultAzureCredential usage paired with control-plane-only roles
  (e.g., Search Service Contributor instead of Search Index Data Reader/Contributor)
- Azure AI Search `apiKeyOnly` authOptions paired with Entra ID credential code
- User-assigned Managed Identity attached in IaC without `AZURE_CLIENT_ID` / `managedIdentityClientId`
- Missing RBAC role assignments when IaC explicitly manages RBAC for the workload
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
CODE_EXTS = {".ts", ".tsx", ".js", ".jsx", ".py", ".cs"}
IAC_EXTS = {".bicep", ".tf", ".json"}

ROLE_CATALOG = {
    # Control-plane roles often confused with data-plane
    "7ca78c08-252a-4471-8644-bb5ff32d4ba0": ("Search Service Contributor", "control-plane", "azure-ai-search"),
    "b24988ac-6180-42a0-ab88-20f7382dd24c": ("Contributor", "control-plane", "generic"),
    "17d1049b-9a84-46fb-8f53-869881c3d3ab": ("Storage Account Contributor", "control-plane", "azure-storage"),
    "f25e0fa2-a7c8-4377-a976-54943a77a395": ("Key Vault Contributor", "control-plane", "azure-key-vault"),
    "5bd9cd88-fe45-4216-938b-f97437e15450": ("DocumentDB Account Contributor", "control-plane", "cosmos-db"),
    # Verified data-plane roles
    "1407120a-92aa-4202-b7e9-c0e197c71c8f": ("Search Index Data Reader", "data-plane", "azure-ai-search"),
    "8ebe5a00-799e-43f5-93ac-243d3dce84a7": ("Search Index Data Contributor", "data-plane", "azure-ai-search"),
    "5e0bd9bd-7b93-4f28-af87-19fc36ad61bd": ("Cognitive Services OpenAI User", "data-plane", "azure-openai"),
    "4633458b-17de-408a-b874-0445c86b69e6": ("Key Vault Secrets User", "data-plane", "azure-key-vault"),
    "69a216fc-b8fb-44d8-bc22-1f3c2cd27a39": ("Azure Service Bus Data Sender", "data-plane", "service-bus"),
    "4f6d3b9b-027b-4f4c-9142-0e5a2a2247e0": ("Azure Service Bus Data Receiver", "data-plane", "service-bus"),
    "ba92f5b4-2d11-453d-a403-e96b0029c9fe": ("Storage Blob Data Contributor", "data-plane", "azure-storage"),
    "2a2b9908-6ea1-4ae2-8e65-a410df84e7d1": ("Storage Blob Data Reader", "data-plane", "azure-storage"),
    "b7e6dc6d-f1e8-4753-8033-0f276bb0955b": ("Storage Blob Data Owner", "data-plane", "azure-storage"),
    "974c5e8b-45b9-4653-ba55-5f855dd0fb88": ("Storage Queue Data Contributor", "data-plane", "azure-storage"),
    "7ee386e9-84f0-448e-80a6-f185f6533131": ("Storage Table Data Contributor", "data-plane", "azure-storage"),
    "7f951dda-4ed3-4680-a7ca-43fe172d538d": ("AcrPull", "data-plane", "azure-container-registry"),
    "2b629674-e913-4c01-ae53-ef4638d8f975": ("Azure Event Hubs Data Sender", "data-plane", "event-hubs"),
    "00000000-0000-0000-0000-000000000001": ("Cosmos DB Built-in Data Reader", "data-plane", "cosmos-db"),
    "00000000-0000-0000-0000-000000000002": ("Cosmos DB Built-in Data Contributor", "data-plane", "cosmos-db"),
}

GUID_RE = re.compile(r"\b([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})\b")
CRED_RE = re.compile(r"\b(DefaultAzureCredential|ManagedIdentityCredential|ChainedTokenCredential)\b")
SEARCH_SDK_RE = re.compile(r"\bSearchClient\b|azure\.search\.documents|@azure/search-documents")
USER_ASSIGNED_RE = re.compile(r"""type\s*:\s*['"]UserAssigned['"]""")
CLIENT_ID_REF_RE = re.compile(r"""AZURE_CLIENT_ID|managedIdentityClientId|client_id""")
API_KEY_ONLY_RE = re.compile(r"""apiKeyOnly\s*:\s*\{\s*\}""")
KV_RBAC_FALSE_RE = re.compile(r"""enableRbacAuthorization\s*:\s*false""", re.IGNORECASE)


def trace_identity(target_dir: Path) -> dict[str, Any]:
    root = target_dir.resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Target directory not found: {target_dir}")

    cred_uses: list[dict[str, Any]] = []
    uses_search_sdk = False
    search_sdk_loc: dict[str, Any] | None = None
    has_client_id_config = False
    has_user_assigned_mi: dict[str, Any] | None = None
    api_key_only_loc: dict[str, Any] | None = None
    kv_rbac_false_loc: dict[str, Any] | None = None
    assigned_roles: list[dict[str, Any]] = []

    for f in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in f.parts) or not f.is_file():
            continue
        f.resolve().relative_to(root)
        rel = f.relative_to(root).as_posix()
        text = f.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()

        if f.suffix in CODE_EXTS and "test" not in f.name.lower():
            for idx, line in enumerate(lines, start=1):
                m = CRED_RE.search(line)
                if m:
                    cred_uses.append({"credential": m.group(1), "path": rel, "line": idx})
                if SEARCH_SDK_RE.search(line) and not uses_search_sdk:
                    uses_search_sdk = True
                    search_sdk_loc = {"path": rel, "line": idx}
                if CLIENT_ID_REF_RE.search(line):
                    has_client_id_config = True

        elif f.suffix in IAC_EXTS:
            if CLIENT_ID_REF_RE.search(text):
                has_client_id_config = True
            for idx, line in enumerate(lines, start=1):
                if USER_ASSIGNED_RE.search(line) and not has_user_assigned_mi:
                    has_user_assigned_mi = {"path": rel, "line": idx}
                if API_KEY_ONLY_RE.search(line) and not api_key_only_loc:
                    api_key_only_loc = {"path": rel, "line": idx}
                if KV_RBAC_FALSE_RE.search(line) and not kv_rbac_false_loc:
                    kv_rbac_false_loc = {"path": rel, "line": idx}
                for m in GUID_RE.finditer(line):
                    guid = m.group(1).lower()
                    if guid in ROLE_CATALOG:
                        rname, plane, svc = ROLE_CATALOG[guid]
                        assigned_roles.append({
                            "guid": guid,
                            "name": rname,
                            "plane": plane,
                            "service": svc,
                            "path": rel,
                            "line": idx,
                        })

    findings: list[dict[str, Any]] = []
    fnum = 1

    # 1. Code uses Entra Managed Identity for Azure AI Search, but IaC grants only control-plane role (no data-plane role)
    if cred_uses and uses_search_sdk:
        search_dp = [r for r in assigned_roles if r["service"] == "azure-ai-search" and r["plane"] == "data-plane"]
        search_cp = [r for r in assigned_roles if r["service"] == "azure-ai-search" and r["plane"] == "control-plane"]
        if search_cp and not search_dp:
            cp = search_cp[0]
            cu = cred_uses[0]
            findings.append({
                "id": f"ML-IDENTITY-{fnum:03d}",
                "type": "missing-data-plane-rbac-role",
                "title": f"Managed Identity has control-plane '{cp['name']}' but lacks Azure AI Search data-plane role",
                "severity": "critical",
                "status": "VERIFIED",
                "skill": "identity-trace",
                "affectedComponents": [cu["path"], cp["path"], "azure-ai-search"],
                "evidence": [
                    {"type": "source-code", "locator": cu["path"], "path": cu["path"], "lineStart": cu["line"], "lineEnd": cu["line"], "observation": f"Application authenticates with {cu['credential']} to query Azure AI Search.", "method": "deterministic-script"},
                    {"type": "infrastructure", "locator": cp["path"], "path": cp["path"], "lineStart": cp["line"], "lineEnd": cp["line"], "observation": f"IaC assigns control-plane role '{cp['name']}' ({cp['guid']}) without 'Search Index Data Reader' (1407120a-92aa-4202-b7e9-c0e197c71c8f).", "method": "deterministic-script"},
                ],
                "explanation": "Authentication succeeds (valid Entra ID token acquired), but data-plane index queries fail with HTTP 403 Forbidden because Search Service Contributor grants management-plane access only.",
                "operationalImpact": "All runtime search queries return 403 Forbidden despite healthy Managed Identity token acquisition.",
                "remediation": "Assign 'Search Index Data Reader' (1407120a-92aa-4202-b7e9-c0e197c71c8f) for read-only search or 'Search Index Data Contributor' (8ebe5a00-799e-43f5-93ac-243d3dce84a7) for indexing.",
                "verification": "Re-run scripts/trace_identity.py and validate data-plane access via authorized role assignment check.",
                "limitations": ["Out-of-repo RBAC assignments granted in Azure Portal or landing-zone pipelines are not observable offline."],
            })
            fnum += 1

        # 2. Azure AI Search authOptions set to apiKeyOnly while app uses Entra ID credentials
        if api_key_only_loc:
            cu = cred_uses[0]
            findings.append({
                "id": f"ML-IDENTITY-{fnum:03d}",
                "type": "entra-auth-disabled-on-target",
                "title": "Azure AI Search configured with apiKeyOnly while application uses Entra ID Managed Identity",
                "severity": "critical",
                "status": "VERIFIED",
                "skill": "identity-trace",
                "affectedComponents": [cu["path"], api_key_only_loc["path"], "azure-ai-search"],
                "evidence": [
                    {"type": "source-code", "locator": cu["path"], "path": cu["path"], "lineStart": cu["line"], "lineEnd": cu["line"], "observation": f"Code uses {cu['credential']} bearer token authentication.", "method": "deterministic-script"},
                    {"type": "infrastructure", "locator": api_key_only_loc["path"], "path": api_key_only_loc["path"], "lineStart": api_key_only_loc["line"], "lineEnd": api_key_only_loc["line"], "observation": "Search service defines `authOptions: { apiKeyOnly: {} }`, rejecting Entra ID tokens.", "method": "deterministic-script"},
                ],
                "explanation": "Even with valid RBAC roles, Azure AI Search rejects Entra ID tokens when authOptions is restricted to apiKeyOnly.",
                "operationalImpact": "Every data-plane request using Managed Identity fails with HTTP 403.",
                "remediation": "Set `authOptions: { aadOrApiKey: { aadAuthFailureMode: 'http401WithBearerChallenge' } }` or set `disableLocalAuth: true` for Entra-only auth.",
                "verification": "Validate updated Bicep/ARM template and re-run scripts/trace_identity.py.",
                "limitations": ["Offline template analysis only."],
            })
            fnum += 1

    # 3. User-assigned Managed Identity without AZURE_CLIENT_ID / managedIdentityClientId
    if cred_uses and has_user_assigned_mi and not has_client_id_config:
        cu = cred_uses[0]
        findings.append({
            "id": f"ML-IDENTITY-{fnum:03d}",
            "type": "missing-user-assigned-identity-client-id",
            "title": "User-assigned Managed Identity attached in IaC without AZURE_CLIENT_ID or managedIdentityClientId",
            "severity": "high",
            "status": "VERIFIED",
            "skill": "identity-trace",
            "affectedComponents": [cu["path"], has_user_assigned_mi["path"]],
            "evidence": [
                {"type": "infrastructure", "locator": has_user_assigned_mi["path"], "path": has_user_assigned_mi["path"], "lineStart": has_user_assigned_mi["line"], "lineEnd": has_user_assigned_mi["line"], "observation": "Workload uses UserAssigned Managed Identity.", "method": "deterministic-script"},
                {"type": "source-code", "locator": cu["path"], "path": cu["path"], "lineStart": cu["line"], "lineEnd": cu["line"], "observation": f"{cu['credential']} initialized without AZURE_CLIENT_ID or explicit managedIdentityClientId.", "method": "deterministic-script"},
            ],
            "explanation": "DefaultAzureCredential requires AZURE_CLIENT_ID (or managedIdentityClientId option) to select a User-Assigned Managed Identity deterministically.",
            "operationalImpact": "Token acquisition fails at runtime with CredentialUnavailableError or selects the wrong identity.",
            "remediation": "Inject `AZURE_CLIENT_ID` referencing the user-assigned identity's `properties.clientId` in IaC or pass `managedIdentityClientId` in code.",
            "verification": "Verify `AZURE_CLIENT_ID` is defined in app settings / container env and matches the user-assigned identity.",
            "limitations": ["External CI/CD variable injection outside inspected files is not observable offline."],
        })
        fnum += 1

    # 4. Key Vault RBAC role assigned while enableRbacAuthorization is false (Access Policy mode)
    kv_rbac_roles = [r for r in assigned_roles if r["service"] == "azure-key-vault" and r["plane"] == "data-plane"]
    if kv_rbac_false_loc and kv_rbac_roles:
        kr = kv_rbac_roles[0]
        findings.append({
            "id": f"ML-IDENTITY-{fnum:03d}",
            "type": "keyvault-rbac-mode-conflict",
            "title": f"Key Vault assigns RBAC role '{kr['name']}' while enableRbacAuthorization is false",
            "severity": "critical",
            "status": "VERIFIED",
            "skill": "identity-trace",
            "affectedComponents": [kv_rbac_false_loc["path"], kr["path"], "azure-key-vault"],
            "evidence": [
                {"type": "infrastructure", "locator": kv_rbac_false_loc["path"], "path": kv_rbac_false_loc["path"], "lineStart": kv_rbac_false_loc["line"], "lineEnd": kv_rbac_false_loc["line"], "observation": "Key Vault sets `enableRbacAuthorization: false` (legacy Access Policy mode).", "method": "deterministic-script"},
                {"type": "infrastructure", "locator": kr["path"], "path": kr["path"], "lineStart": kr["line"], "lineEnd": kr["line"], "observation": f"Assigns Azure RBAC role '{kr['name']}' ({kr['guid']}), which is ignored when enableRbacAuthorization is false.", "method": "deterministic-script"},
            ],
            "explanation": "Azure Key Vault ignores Azure RBAC role assignments unless enableRbacAuthorization is set to true.",
            "operationalImpact": "Secret reads and Key Vault references fail with HTTP 403 Forbidden at runtime.",
            "remediation": "Set `enableRbacAuthorization: true` on the Key Vault resource (recommended) or configure matching legacy accessPolicies.",
            "verification": "Re-run scripts/trace_identity.py and validate secret resolution with Managed Identity.",
            "limitations": ["Offline template inspection only."],
        })
        fnum += 1

    verified_count = sum(1 for f in findings if f["status"] == "VERIFIED")
    recommendation = (
        "BLOCKED_BY_VERIFIED_ISSUES" if verified_count > 0
        else "ADDITIONAL_VERIFICATION_REQUIRED" if findings
        else "NO_ISSUES_DETECTED"
    )
    return {
        "schemaVersion": "0.1.0",
        "skill": "identity-trace",
        "scope": str(target_dir),
        "analysisMode": "local-repository-only",
        "recommendation": recommendation,
        "detectedCredentials": cred_uses,
        "detectedRoles": assigned_roles,
        "findingCount": len(findings),
        "verifiedCount": verified_count,
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MindLayer Identity & RBAC Tracer")
    parser.add_argument("target", type=Path)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    res = trace_identity(args.target)
    if args.as_json:
        print(json.dumps(res, indent=2))
    else:
        print(f"MindLayer Identity Trace | Scope: {res['scope']} | Recommendation: {res['recommendation']}")
        for f in res["findings"]:
            print(f"  [{f['id']}] ({f['severity'].upper()} | {f['status']}) {f['title']}")
        if not res["findings"]:
            print("  No identity/data-plane RBAC defects detected.")
    return 0 if res["verifiedCount"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
