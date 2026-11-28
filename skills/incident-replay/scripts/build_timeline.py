#!/usr/bin/env python3
"""Deterministic Incident Timeline Normalizer for MindLayer.

Stdlib-only. Read-only. Path-traversal safe. No network calls.
Parses exported JSON, JSONL, and timestamped log files in a directory,
redacts sensitive credentials/tokens, sorts events chronologically in UTC,
and highlights candidate changes preceding the first error spike.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ISO_TS_RE = re.compile(r"(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)")
SECRET_REDACT_PATTERNS = [
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._-]+", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"(api[-_]?key|AccountKey|SharedAccessKey|sig|password|secret)\s*[:=]\s*[^\s;,&\"']+", re.IGNORECASE), r"\1=[REDACTED]"),
]


def redact(text: str) -> str:
    out = text
    for pat, repl in SECRET_REDACT_PATTERNS:
        out = pat.sub(repl, out)
    return out


def normalize_ts(raw: str) -> str | None:
    cleaned = raw.strip().replace(" ", "T")
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(cleaned)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def classify_event(text: str, explicit_cat: str | None = None) -> str:
    if explicit_cat:
        return explicit_cat.lower()
    low = text.lower()
    if any(k in low for k in ("deploy", "migration", "commit", "config update", "roleassignment", "bicep", "release")):
        return "change"
    if any(k in low for k in ("error", "exception", "500", "403", "401", "429", "timeout", "failed", "crash")):
        return "symptom"
    if any(k in low for k in ("rollback", "recovered", "mitigated", "healthy", "restored")):
        return "recovery"
    return "info"


def build_timeline(artifacts_dir: Path) -> dict[str, Any]:
    root = artifacts_dir.resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Artifacts directory not found: {artifacts_dir}")

    events: list[dict[str, Any]] = []
    for f in sorted(root.rglob("*")):
        if not f.is_file() or f.suffix not in {".log", ".txt", ".jsonl", ".json"}:
            continue
        f.resolve().relative_to(root)
        rel = f.relative_to(root).as_posix()
        text = f.read_text(encoding="utf-8", errors="replace")

        if f.suffix == ".json":
            try:
                payload = json.loads(text)
            except json.JSONDecodeError:
                continue
            records = payload if isinstance(payload, list) else payload.get("events", [])
            for idx, rec in enumerate(records, start=1):
                if not isinstance(rec, dict):
                    continue
                ts = normalize_ts(str(rec.get("timestamp") or rec.get("time") or ""))
                if not ts:
                    continue
                msg = redact(str(rec.get("message") or rec.get("summary") or json.dumps(rec)))
                events.append({
                    "timestampUtc": ts,
                    "category": classify_event(msg, rec.get("category")),
                    "source": f"{rel}#{idx}",
                    "message": msg[:300],
                })
        elif f.suffix == ".jsonl":
            for idx, line in enumerate(text.splitlines(), start=1):
                if not line.strip():
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                ts = normalize_ts(str(rec.get("timestamp") or rec.get("time") or ""))
                if not ts:
                    continue
                msg = redact(str(rec.get("message") or rec.get("summary") or line))
                events.append({
                    "timestampUtc": ts,
                    "category": classify_event(msg, rec.get("category")),
                    "source": f"{rel}:{idx}",
                    "message": msg[:300],
                })
        else:
            for idx, line in enumerate(text.splitlines(), start=1):
                m = ISO_TS_RE.search(line)
                if not m:
                    continue
                ts = normalize_ts(m.group(1))
                if not ts:
                    continue
                msg = redact(line.strip())
                events.append({
                    "timestampUtc": ts,
                    "category": classify_event(msg),
                    "source": f"{rel}:{idx}",
                    "message": msg[:300],
                })

    events.sort(key=lambda e: (e["timestampUtc"], e["source"]))
    first_symptom = next((e for e in events if e["category"] == "symptom"), None)
    preceding_changes = [
        e for e in events
        if e["category"] == "change" and (first_symptom is None or e["timestampUtc"] <= first_symptom["timestampUtc"])
    ]
    return {
        "schemaVersion": "0.1.0",
        "skill": "incident-replay",
        "analysisMode": "exported-artifacts",
        "eventCount": len(events),
        "firstSymptom": first_symptom,
        "precedingCandidateChanges": preceding_changes,
        "causationNote": "Preceding changes are temporally correlated candidates only; verify technical mechanism before declaring root cause.",
        "timeline": events,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MindLayer Incident Timeline Builder")
    parser.add_argument("artifacts_dir", type=Path)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    res = build_timeline(args.artifacts_dir)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
