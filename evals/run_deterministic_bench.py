#!/usr/bin/env python3
"""MindLayer Bench — Deterministic Validation & Script Benchmark Runner.

Validates all evaluation cases under `evals/*/cases.json`:
1. Verifies required schema fields and unique case IDs (>= 50 cases required).
2. Verifies every non-synthetic fixture path exists in the repository.
3. Executes deterministic script checks for cases declaring `deterministicCheck`.
4. Reports model-based evaluations honestly as `not_run` (never fabricates LLM scores).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
EVALS_DIR = REPO_ROOT / "evals"

# Import deterministic skill modules
for p in (
    REPO_ROOT / "skills" / "cloud-contracts" / "scripts",
    REPO_ROOT / "skills" / "tenant-isolation" / "scripts",
    REPO_ROOT / "skills" / "cost-impact" / "scripts",
    REPO_ROOT / "skills" / "rollback-plan" / "scripts",
    REPO_ROOT / "skills" / "implementation-proof" / "scripts",
    REPO_ROOT / "skills" / "identity-trace" / "scripts",
    REPO_ROOT / "skills" / "change-review" / "scripts",
):
    sys.path.insert(0, str(p))

from compare_contracts import analyze_contracts  # noqa: E402
from audit_tenant_isolation import audit_directory  # noqa: E402
from estimate_cost import analyze_cost_impact  # noqa: E402
from analyze_rollback import analyze_rollback  # noqa: E402
from check_implementation import scan_implementation  # noqa: E402
from trace_identity import trace_identity  # noqa: E402
from route_review import route_files  # noqa: E402

REQUIRED_FIELDS = {
    "caseId",
    "category",
    "userTask",
    "fixtureRepository",
    "revisionOrChange",
    "expectedSkillActivation",
    "expectedFindings",
    "requiredSupportingEvidence",
    "acceptableAlternatives",
    "forbiddenBehavior",
    "expectedUncertainty",
    "successCriteria",
    "modelEvaluationStatus",
}


def run_deterministic_check(case: dict[str, Any]) -> tuple[bool, str]:
    chk = case.get("deterministicCheck")
    if not chk:
        return True, "structural-only"
    script = chk["script"]
    fix = REPO_ROOT / case["fixtureRepository"]

    if script == "cloud-contracts":
        res = analyze_contracts(fix)
        ok = res["recommendation"] == chk["expectRecommendation"]
        return ok, f"got {res['recommendation']}"
    if script == "tenant-isolation":
        res = audit_directory(fix)
        ok = res["recommendation"] == chk["expectRecommendation"]
        return ok, f"got {res['recommendation']}"
    if script == "cost-impact":
        res = analyze_cost_impact(fix / "before", fix / "after")
        ok = len(res["findings"]) >= chk.get("expectMinFindings", 1)
        return ok, f"findings={len(res['findings'])}"
    if script == "rollback-plan":
        res = analyze_rollback(fix)
        ok = res["recommendation"] == chk["expectRecommendation"]
        return ok, f"got {res['recommendation']}"
    if script == "implementation-proof":
        res = scan_implementation(fix)
        ok = res["recommendation"] == chk["expectRecommendation"]
        return ok, f"got {res['recommendation']}"
    if script == "identity-trace":
        res = trace_identity(fix)
        ok = res["recommendation"] == chk["expectRecommendation"]
        return ok, f"got {res['recommendation']}"
    if script == "healthy-all":
        recs = [
            analyze_contracts(fix)["recommendation"],
            audit_directory(fix)["recommendation"],
            trace_identity(fix)["recommendation"],
            scan_implementation(fix)["recommendation"],
            analyze_rollback(fix)["recommendation"],
        ]
        ok = all(r == chk["expectRecommendation"] for r in recs)
        return ok, f"recs={recs}"
    if script == "change-review-router":
        res = route_files(chk["files"])
        if "expectTriviallySafe" in chk:
            ok = res["triviallySafeOnly"] == chk["expectTriviallySafe"]
            return ok, f"triviallySafeOnly={res['triviallySafeOnly']}"
        routed = {x["skill"] for x in res["routedSkills"]}
        expected = set(chk.get("expectRouted", []))
        ok = expected.issubset(routed)
        return ok, f"routed={sorted(routed)}"
    return False, f"unknown script {script}"


def run_bench() -> dict[str, Any]:
    case_files = sorted(EVALS_DIR.glob("*/cases.json"))
    all_cases: list[dict[str, Any]] = []
    errors: list[str] = []
    seen_ids: set[str] = set()
    category_counts: dict[str, int] = {}
    det_passed = 0
    det_total = 0

    for cf in case_files:
        items = json.loads(cf.read_text(encoding="utf-8"))
        for item in items:
            cid = item.get("caseId", "<missing>")
            missing = REQUIRED_FIELDS - set(item.keys())
            if missing:
                errors.append(f"{cid}: missing fields {sorted(missing)}")
            if cid in seen_ids:
                errors.append(f"{cid}: duplicate caseId")
            seen_ids.add(cid)

            cat = item.get("category", "unknown")
            category_counts[cat] = category_counts.get(cat, 0) + 1

            fix_ref = item.get("fixtureRepository", "")
            if not fix_ref.startswith("synthetic:"):
                if not (REPO_ROOT / fix_ref).exists():
                    errors.append(f"{cid}: referenced fixture not found: {fix_ref}")

            if "deterministicCheck" in item:
                det_total += 1
                ok, detail = run_deterministic_check(item)
                if ok:
                    det_passed += 1
                else:
                    errors.append(f"{cid}: deterministic check failed ({detail})")
            all_cases.append(item)

    if len(all_cases) < 50:
        errors.append(f"Expected >= 50 evaluation cases, found {len(all_cases)}")

    model_not_run = sum(1 for c in all_cases if c.get("modelEvaluationStatus") == "not_run")
    return {
        "suite": "MindLayer Bench",
        "totalCases": len(all_cases),
        "categoryCounts": category_counts,
        "deterministicChecksPassed": det_passed,
        "deterministicChecksTotal": det_total,
        "modelEvaluationsNotRun": model_not_run,
        "valid": len(errors) == 0,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run MindLayer Bench deterministic validation")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    summary = run_bench()
    if args.as_json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"MindLayer Bench: {summary['totalCases']} cases across {len(summary['categoryCounts'])} categories")
        for cat, cnt in sorted(summary["categoryCounts"].items()):
            print(f"  - {cat:<18}: {cnt} cases")
        print(f"Deterministic checks: {summary['deterministicChecksPassed']}/{summary['deterministicChecksTotal']} PASSED")
        print(f"Model-based evaluations: {summary['modelEvaluationsNotRun']} marked not_run (actual results only)")
        if summary["errors"]:
            for err in summary["errors"]:
                print(f"  ERROR: {err}", file=sys.stderr)
    return 0 if summary["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
