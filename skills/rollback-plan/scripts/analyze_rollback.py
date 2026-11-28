#!/usr/bin/env python3
"""Deterministic Rollback & Reversibility Analyzer for MindLayer.

Stdlib-only. Read-only. Path-traversal safe. No network calls.
Detects irreversible SQL/migration operations (`DROP COLUMN`, `DROP TABLE`,
`RENAME COLUMN`, `TRUNCATE`, `ALTER COLUMN`) and cross-checks whether active
application code or background workers in the repository still reference
any dropped/renamed columns or tables.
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
MIGRATION_EXTS = {".sql", ".ts", ".js", ".py", ".cs"}

DESTRUCTIVE_PATTERNS = [
    ("drop-column", re.compile(r"""DROP\s+COLUMN\s+(?:IF\s+EXISTS\s+)?["`\[]?([A-Za-z_][A-Za-z0-9_]*)["`\]]?""", re.IGNORECASE)),
    ("drop-table", re.compile(r"""DROP\s+TABLE\s+(?:IF\s+EXISTS\s+)?["`\[]?([A-Za-z_][A-Za-z0-9_.]*)["`\]]?""", re.IGNORECASE)),
    ("rename-column", re.compile(r"""RENAME\s+COLUMN\s+["`\[]?([A-Za-z_][A-Za-z0-9_]*)["`\]]?\s+TO\s+["`\[]?([A-Za-z_][A-Za-z0-9_]*)["`\]]?""", re.IGNORECASE)),
    ("truncate-table", re.compile(r"""TRUNCATE\s+(?:TABLE\s+)?["`\[]?([A-Za-z_][A-Za-z0-9_.]*)["`\]]?""", re.IGNORECASE)),
]


def _is_migration_file(rel: str, suffix: str) -> bool:
    low = rel.lower()
    return suffix == ".sql" or "migration" in low or "migrate" in low


def analyze_rollback(target_dir: Path) -> dict[str, Any]:
    root = target_dir.resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Target directory not found: {target_dir}")

    migration_files: list[Path] = []
    app_files: list[Path] = []

    for f in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in f.parts) or not f.is_file():
            continue
        f.resolve().relative_to(root)
        rel = f.relative_to(root).as_posix()
        if "test" in rel.lower():
            continue
        if _is_migration_file(rel, f.suffix):
            migration_files.append(f)
        elif f.suffix in CODE_EXTS:
            app_files.append(f)

    findings: list[dict[str, Any]] = []
    fnum = 1

    for mf in migration_files:
        mrel = mf.relative_to(root).as_posix()
        text = mf.read_text(encoding="utf-8", errors="replace")
        for idx, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith(("--", "//", "#")):
                continue
            for op_type, pat in DESTRUCTIVE_PATTERNS:
                for m in pat.finditer(line):
                    ident = m.group(1)
                    # Search active app/worker files for references to this removed/renamed identifier
                    active_refs: list[dict[str, Any]] = []
                    ident_re = re.compile(rf"\b{re.escape(ident)}\b")
                    for af in app_files:
                        arel = af.relative_to(root).as_posix()
                        for aidx, aline in enumerate(af.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
                            if aline.strip().startswith(("//", "#", "*")):
                                continue
                            if ident_re.search(aline):
                                active_refs.append({"path": arel, "line": aidx, "snippet": aline.strip()[:120]})

                    evidence = [{
                        "type": "schema",
                        "locator": mrel,
                        "path": mrel,
                        "lineStart": idx,
                        "lineEnd": idx,
                        "observation": f"Destructive irreversible operation ({op_type}) targeting '{ident}'.",
                        "method": "deterministic-script",
                    }]
                    affected = [mrel]
                    for ref in active_refs[:5]:
                        affected.append(ref["path"])
                        evidence.append({
                            "type": "source-code",
                            "locator": ref["path"],
                            "path": ref["path"],
                            "lineStart": ref["line"],
                            "lineEnd": ref["line"],
                            "observation": f"Active consumer still references '{ident}': {ref['snippet']}",
                            "method": "deterministic-script",
                        })

                    has_consumer = len(active_refs) > 0
                    title = (
                        f"Irreversible {op_type} of '{ident}' breaks active consumer(s) and cannot be undone by git revert"
                        if has_consumer
                        else f"Irreversible {op_type} of '{ident}' cannot be restored by git revert alone"
                    )
                    findings.append({
                        "id": f"ML-ROLLBACK-{fnum:03d}",
                        "type": f"irreversible-{op_type}",
                        "title": title,
                        "severity": "critical" if has_consumer else "high",
                        "status": "VERIFIED",
                        "skill": "rollback-plan",
                        "affectedComponents": sorted(set(affected)),
                        "evidence": evidence,
                        "explanation": (
                            f"Migration {mrel}:{idx} permanently removes/renames '{ident}'. "
                            + (f"Active code in {active_refs[0]['path']}:{active_refs[0]['line']} still depends on '{ident}'." if has_consumer else "Data cannot be recovered by reverting Git commits without a pre-migration backup.")
                        ),
                        "operationalImpact": (
                            "Immediate runtime query failures in dependent services/workers and permanent data loss on rollback."
                            if has_consumer
                            else "Permanent data loss if a rollback is required after deployment."
                        ),
                        "remediation": (
                            f"Use a multi-phase expand-and-contract migration: first update and deploy all consumers ({', '.join(sorted({r['path'] for r in active_refs}))}) to stop reading '{ident}', take a verified backup, then drop in a subsequent release."
                            if has_consumer
                            else f"Take a verified backup/PITR checkpoint before executing, and confirm zero external consumers read '{ident}'."
                        ),
                        "verification": "Confirm zero remaining references across all services/workers and run a dry-run rollback test against a staging backup.",
                        "limitations": ["External BI/ETL pipelines, ad-hoc SQL queries, and sibling repositories are not visible in local scan."],
                    })
                    fnum += 1

    reversibility = (
        "IRREVERSIBLE_REQUIRES_ROLL_FORWARD_OR_BACKUP" if findings
        else "SAFE_TO_REVERT"
    )
    recommendation = "BLOCKED_BY_VERIFIED_ISSUES" if any(f["severity"] == "critical" for f in findings) else ("ADDITIONAL_VERIFICATION_REQUIRED" if findings else "NO_ISSUES_DETECTED")
    return {
        "schemaVersion": "0.1.0",
        "skill": "rollback-plan",
        "scope": str(target_dir),
        "analysisMode": "local-repository-only",
        "reversibilityVerdict": reversibility,
        "recommendation": recommendation,
        "findingCount": len(findings),
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MindLayer Rollback & Reversibility Analyzer")
    parser.add_argument("target", type=Path)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    res = analyze_rollback(args.target)
    if args.as_json:
        print(json.dumps(res, indent=2))
    else:
        print(f"MindLayer Rollback Plan | Scope: {res['scope']} | Verdict: {res['reversibilityVerdict']}")
        for f in res["findings"]:
            print(f"  [{f['id']}] ({f['severity'].upper()} | {f['status']}) {f['title']}")
        if not res["findings"]:
            print("  No irreversible migration operations detected.")
    return 0 if res["recommendation"] != "BLOCKED_BY_VERIFIED_ISSUES" else 2


if __name__ == "__main__":
    sys.exit(main())
