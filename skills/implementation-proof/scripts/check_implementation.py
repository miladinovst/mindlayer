#!/usr/bin/env python3
"""Deterministic Implementation-Proof Scanner for MindLayer.

Stdlib-only. Read-only. Path-traversal safe. No network calls.
Detects high-signal fake/incomplete implementation indicators in non-test code:
- Hardcoded success responses in mutating handlers without side-effect calls
- Placeholder/stub markers (`NotImplementedError`, `throw new Error('Not implemented')`, stub/mock return comments)
- Empty/swallowed exception blocks (`catch (...) {}`, `except Exception: pass`)
- Unwired UI click handlers (`onClick={() => {}}`)
- Missing runtime dependencies in package.json for imported third-party packages
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", "tests", "__tests__", "__mocks__"}
CODE_EXTS = {".ts", ".tsx", ".js", ".jsx", ".py", ".cs"}

STUB_PATTERNS = [
    (re.compile(r"""raise\s+NotImplementedError"""), "not-implemented-error", "Function raises NotImplementedError in production path."),
    (re.compile(r"""throw\s+new\s+Error\(\s*['"][^'"]*not\s+implemented""", re.IGNORECASE), "not-implemented-error", "Function throws Not Implemented error in production path."),
    (re.compile(r"""onClick\s*=\s*\{\s*\(\s*\)\s*=>\s*\{\s*(?://[^\n]*)?\s*\}\s*\}"""), "unwired-ui-handler", "UI onClick handler is an empty no-op function."),
    (re.compile(r"""catch\s*\([^)]*\)\s*\{\s*\}"""), "swallowed-exception", "Empty catch block silently swallows exceptions."),
    (re.compile(r"""except(?:\s+Exception)?\s*:\s*pass\b"""), "swallowed-exception", "Empty except block silently swallows exceptions."),
    (re.compile(r"""(?:TODO|FIXME|PLACEHOLDER|STUB)\s*:?\s*(?:implement|wire|connect|fake|mock|hardcoded)""", re.IGNORECASE), "stub-placeholder", "Explicit stub/placeholder marker found in production source."),
]

MUTATING_HANDLER_RE = re.compile(
    r"""(?:app|router)\.(?:post|put|patch|delete)\(\s*['"]([^'"]+)['"]|@(?:app|router)\.(?:post|put|patch|delete)\(\s*['"]([^'"]+)['"]""",
    re.IGNORECASE,
)
SIDE_EFFECT_RE = re.compile(
    r"""\b(?:save|insert|create|update|delete|remove|upload|sendMessages|send|publish|enqueue|write|execute|commit|upsert|mergeOrUploadDocuments|uploadDocuments|indexDocument|persist|dispatch|put|post)\s*\(""",
    re.IGNORECASE,
)
HARDCODED_OK_RE = re.compile(
    r"""(?:status\s*:\s*['"](?:ok|queued|accepted|success|uploaded|processed)['"]|['"]status['"]\s*:\s*['"](?:ok|queued|accepted|success|uploaded|processed)['"]|success\s*:\s*true)""",
    re.IGNORECASE,
)
TS_IMPORT_RE = re.compile(r"""import\s+[^'"]*?\s+from\s+['"]([^.'"/][^'"]*)['"]""")
NODE_BUILTINS = {"fs", "path", "crypto", "http", "https", "url", "util", "stream", "events", "os", "child_process", "buffer", "node:fs", "node:path", "node:crypto", "node:http", "node:test", "node:assert"}


def _pkg_root_name(specifier: str) -> str:
    if specifier.startswith("@"):
        parts = specifier.split("/")
        return "/".join(parts[:2])
    return specifier.split("/")[0]


def scan_implementation(target_dir: Path) -> dict[str, Any]:
    root = target_dir.resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Target directory not found: {target_dir}")

    declared_npm_deps: set[str] | None = None
    pkg_json = root / "package.json"
    if pkg_json.exists():
        try:
            pdata = json.loads(pkg_json.read_text(encoding="utf-8"))
            declared_npm_deps = set(pdata.get("dependencies", {}).keys()) | set(pdata.get("peerDependencies", {}).keys())
        except json.JSONDecodeError:
            declared_npm_deps = None

    findings: list[dict[str, Any]] = []
    fnum = 1

    for f in sorted(root.rglob("*")):
        if not f.is_file():
            continue
        f.resolve().relative_to(root)
        rel_path = f.relative_to(root)
        if any(part in SKIP_DIRS for part in rel_path.parts):
            continue
        if f.suffix not in CODE_EXTS or "test" in f.name.lower() or "spec" in f.name.lower() or "mock" in f.name.lower():
            continue
        rel = rel_path.as_posix()
        text = f.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()

        # 1. Direct stub/swallowed-error patterns
        for idx, line in enumerate(lines, start=1):
            for pat, ftype, obs in STUB_PATTERNS:
                if pat.search(line):
                    findings.append({
                        "id": f"ML-PROOF-{fnum:03d}",
                        "type": ftype,
                        "title": f"{ftype.replace('-', ' ').title()} detected in {rel}:{idx}",
                        "severity": "high" if ftype != "stub-placeholder" else "medium",
                        "status": "VERIFIED" if ftype != "stub-placeholder" else "INFERRED",
                        "skill": "implementation-proof",
                        "affectedComponents": [rel],
                        "evidence": [{
                            "type": "source-code",
                            "locator": rel,
                            "path": rel,
                            "lineStart": idx,
                            "lineEnd": idx,
                            "observation": f"{obs} Code: `{line.strip()[:120]}`",
                            "method": "deterministic-script",
                        }],
                        "explanation": obs,
                        "operationalImpact": "Claimed functionality fails silently or does not execute.",
                        "remediation": "Implement the real operation and proper error handling, then add a behavioral test.",
                        "verification": "Execute an end-to-end test verifying observable side effects and failure propagation.",
                        "limitations": ["Static scan cannot prove whether a commented TODO blocks runtime behavior without manual inspection."],
                    })
                    fnum += 1

        # 2. Mutating HTTP handlers returning hardcoded success without any side-effect call
        for idx, line in enumerate(lines, start=1):
            m = MUTATING_HANDLER_RE.search(line)
            if not m:
                continue
            route = m.group(1) or m.group(2)
            if "health" in route.lower() or "ping" in route.lower():
                continue
            # Inspect handler body after route declaration line so route path strings do not match
            block_lines = lines[idx : min(len(lines), idx + 22)]
            # Strip comments from side-effect check so comments claiming to save don't fool us
            code_only = "\n".join(l for l in block_lines if not l.strip().startswith(("//", "#", "*")))
            if HARDCODED_OK_RE.search(code_only) and not SIDE_EFFECT_RE.search(code_only):
                findings.append({
                    "id": f"ML-PROOF-{fnum:03d}",
                    "type": "fake-mutating-endpoint",
                    "title": f"Mutating endpoint '{route}' returns success without observable persistence or dispatch",
                    "severity": "critical",
                    "status": "VERIFIED",
                    "skill": "implementation-proof",
                    "affectedComponents": [rel, route],
                    "evidence": [{
                        "type": "source-code",
                        "locator": rel,
                        "path": rel,
                        "lineStart": idx,
                        "lineEnd": min(len(lines), idx + 15),
                        "observation": f"Handler for '{route}' returns a hardcoded success payload with no storage, database, or queue side-effect call.",
                        "method": "deterministic-script",
                    }],
                    "explanation": "The endpoint responds as if the mutation succeeded while dropping the user's request without persisting state or enqueueing work.",
                    "operationalImpact": "Silent data loss; users receive success confirmations while no downstream processing occurs.",
                    "remediation": f"Wire '{route}' to the real persistence/queue service and propagate failures as 5xx/4xx responses.",
                    "verification": f"Write a test calling '{route}' and asserting the storage/queue mock or emulator actually receives the payload.",
                    "limitations": ["Inspect helper calls if side effects are delegated to a custom non-standard method name."],
                })
                fnum += 1

        # 3. Missing package.json dependency check for TS/JS imports
        if declared_npm_deps is not None and f.suffix in {".ts", ".tsx", ".js", ".jsx"}:
            for idx, line in enumerate(lines, start=1):
                m_imp = TS_IMPORT_RE.search(line)
                if m_imp:
                    pkg = _pkg_root_name(m_imp.group(1))
                    if pkg not in NODE_BUILTINS and pkg not in declared_npm_deps:
                        findings.append({
                            "id": f"ML-PROOF-{fnum:03d}",
                            "type": "undeclared-package-import",
                            "title": f"Imported package '{pkg}' is not declared in package.json dependencies",
                            "severity": "high",
                            "status": "VERIFIED",
                            "skill": "implementation-proof",
                            "affectedComponents": [rel, "package.json"],
                            "evidence": [
                                {"type": "source-code", "locator": rel, "path": rel, "lineStart": idx, "lineEnd": idx, "observation": f"Imports '{pkg}'", "method": "deterministic-script"},
                                {"type": "configuration", "locator": "package.json", "path": "package.json", "observation": f"'{pkg}' absent from dependencies/peerDependencies", "method": "deterministic-script"},
                            ],
                            "explanation": "Code imports a package that is not declared in runtime dependencies (may be hallucinated or only present locally).",
                            "operationalImpact": "Build or production container startup fails with MODULE_NOT_FOUND.",
                            "remediation": f"Verify '{pkg}' is a real official package and add it to package.json dependencies, or remove the invalid import.",
                            "verification": "Run clean install and build/typecheck.",
                            "limitations": ["Workspace monorepo hoisted root package.json dependencies are not traversed outside target root."],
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
        "skill": "implementation-proof",
        "scope": str(target_dir),
        "analysisMode": "local-repository-only",
        "recommendation": recommendation,
        "findingCount": len(findings),
        "verifiedCount": verified_count,
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MindLayer Implementation Proof Scanner")
    parser.add_argument("target", type=Path)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    res = scan_implementation(args.target)
    if args.as_json:
        print(json.dumps(res, indent=2))
    else:
        print(f"MindLayer Implementation Proof | Scope: {res['scope']} | Recommendation: {res['recommendation']}")
        for f in res["findings"]:
            ev = f["evidence"][0]
            print(f"  [{f['id']}] ({f['severity'].upper()} | {f['status']}) {f['title']} ({ev['path']}:{ev.get('lineStart', '?')})")
        if not res["findings"]:
            print("  No fake implementations or stub defects detected.")
    return 0 if res["verifiedCount"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
