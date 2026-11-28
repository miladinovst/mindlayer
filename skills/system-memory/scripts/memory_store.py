#!/usr/bin/env python3
"""Deterministic Local System Memory Store (`.mindlayer/`) CLI for MindLayer.

Stdlib-only. Read-only by default; write operations require `--authorize-write`.
Path-traversal safe. Rejects secret patterns before writing. No network calls.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SECRET_PATTERNS = [
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{24,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"AccountKey=[A-Za-z0-9+/=]{20,}"),
    re.compile(r"SharedAccessKey=[A-Za-z0-9+/=]{20,}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def safe_resolve(root: Path, rel: str) -> Path:
    rr = root.resolve()
    cand = (rr / rel).resolve()
    cand.relative_to(rr)
    return cand


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def contains_secret(text: str) -> bool:
    return any(p.search(text) for p in SECRET_PATTERNS)


def init_store(repo_root: Path, authorize_write: bool) -> dict[str, Any]:
    if not authorize_write:
        raise PermissionError("Refusing to create .mindlayer/ without explicit --authorize-write flag.")
    mem_dir = repo_root.resolve() / ".mindlayer"
    mem_dir.mkdir(parents=True, exist_ok=True)
    now = utc_now()
    files = {
        "manifest.json": {
            "schemaVersion": "0.1.0",
            "enabled": True,
            "repository": repo_root.resolve().name,
            "createdAt": now,
            "updatedAt": now,
        },
        "architecture.json": {
            "schemaVersion": "0.1.0",
            "repository": {"name": repo_root.resolve().name, "partial": True},
            "generatedAt": now,
            "nodes": [],
            "edges": [],
            "knownGaps": [],
        },
        "contracts.json": {"schemaVersion": "0.1.0", "contracts": []},
        "invariants.json": {"schemaVersion": "0.1.0", "invariants": []},
        "decisions.json": {"schemaVersion": "0.1.0", "decisions": []},
    }
    created: list[str] = []
    for fname, content in files.items():
        fpath = mem_dir / fname
        if not fpath.exists():
            fpath.write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")
            created.append(fname)
    ev_path = mem_dir / "evidence.jsonl"
    if not ev_path.exists():
        ev_path.write_text("", encoding="utf-8")
        created.append("evidence.jsonl")
    return {"initialized": True, "path": str(mem_dir), "createdFiles": created}


def add_invariant(
    repo_root: Path,
    inv_id: str,
    statement: str,
    scope: str,
    evidence_path: str,
    line_start: int,
    line_end: int,
    observation: str,
    severity: str,
    authorize_write: bool,
) -> dict[str, Any]:
    if not authorize_write:
        raise PermissionError("Refusing to write to .mindlayer/ without explicit --authorize-write flag.")
    for field in (statement, observation):
        if contains_secret(field):
            raise ValueError("Refused to store record: potential secret pattern detected.")

    target_file = safe_resolve(repo_root, evidence_path)
    if not target_file.exists():
        raise FileNotFoundError(f"Evidence file does not exist: {evidence_path}")
    file_hash = sha256_file(target_file)
    rel_norm = target_file.relative_to(repo_root.resolve()).as_posix()

    mem_dir = repo_root.resolve() / ".mindlayer"
    inv_file = mem_dir / "invariants.json"
    if not inv_file.exists():
        init_store(repo_root, authorize_write=True)
    data = json.loads(inv_file.read_text(encoding="utf-8"))
    record = {
        "id": inv_id,
        "statement": statement,
        "status": "VERIFIED",
        "scope": scope,
        "severityIfViolated": severity,
        "evidence": [{
            "type": "source-code",
            "locator": rel_norm,
            "path": rel_norm,
            "lineStart": line_start,
            "lineEnd": line_end,
            "observation": observation,
            "method": "static-inspection",
            "contentSha256": file_hash,
            "verifiedAt": utc_now(),
        }],
    }
    data["invariants"] = [i for i in data.get("invariants", []) if i.get("id") != inv_id] + [record]
    inv_file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    # Append provenance line to evidence.jsonl
    with (mem_dir / "evidence.jsonl").open("a", encoding="utf-8") as ef:
        ef.write(json.dumps({"owner": inv_id, **record["evidence"][0]}) + "\n")
    return record


def check_stale(repo_root: Path) -> dict[str, Any]:
    mem_dir = repo_root.resolve() / ".mindlayer"
    if not mem_dir.exists():
        return {"exists": False, "enabled": False, "staleCount": 0, "staleItems": []}
    manifest = json.loads((mem_dir / "manifest.json").read_text(encoding="utf-8")) if (mem_dir / "manifest.json").exists() else {"enabled": True}
    if not manifest.get("enabled", True):
        return {"exists": True, "enabled": False, "staleCount": 0, "staleItems": []}

    stale: list[dict[str, Any]] = []

    def inspect(owner: str, ev_list: list[dict[str, Any]]) -> None:
        for ev in ev_list:
            rel = ev.get("path") or ev.get("locator", "")
            if not rel or rel.startswith(("http://", "https://")):
                continue
            try:
                p = safe_resolve(repo_root, rel)
            except ValueError as err:
                stale.append({"owner": owner, "path": rel, "reason": str(err)})
                continue
            if not p.exists():
                stale.append({"owner": owner, "path": rel, "reason": "referenced-file-missing"})
                continue
            expected_sha = ev.get("contentSha256")
            if expected_sha and sha256_file(p) != expected_sha:
                stale.append({"owner": owner, "path": rel, "reason": "content-hash-changed"})

    for store_name, list_key in (
        ("invariants.json", "invariants"),
        ("contracts.json", "contracts"),
        ("decisions.json", "decisions"),
    ):
        sf = mem_dir / store_name
        if sf.exists():
            sdata = json.loads(sf.read_text(encoding="utf-8"))
            for item in sdata.get(list_key, []):
                inspect(item.get("id", store_name), item.get("evidence", []))

    arch_file = mem_dir / "architecture.json"
    if arch_file.exists():
        adata = json.loads(arch_file.read_text(encoding="utf-8"))
        for edge in adata.get("edges", []):
            inspect(f"{edge.get('source')}->{edge.get('target')}", edge.get("evidence", []))

    return {"exists": True, "enabled": True, "staleCount": len(stale), "staleItems": stale}


def status_store(repo_root: Path) -> dict[str, Any]:
    mem_dir = repo_root.resolve() / ".mindlayer"
    if not mem_dir.exists():
        return {"exists": False, "path": str(mem_dir)}
    counts: dict[str, int] = {}
    for fname, key in (
        ("architecture.json", "edges"),
        ("contracts.json", "contracts"),
        ("invariants.json", "invariants"),
        ("decisions.json", "decisions"),
    ):
        p = mem_dir / fname
        counts[fname] = len(json.loads(p.read_text(encoding="utf-8")).get(key, [])) if p.exists() else 0
    stale = check_stale(repo_root)
    return {"exists": True, "enabled": stale["enabled"], "counts": counts, "staleCount": stale["staleCount"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MindLayer System Memory (.mindlayer/) CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_st = sub.add_parser("status")
    p_st.add_argument("--repo", type=Path, default=Path("."))

    p_stale = sub.add_parser("stale")
    p_stale.add_argument("--repo", type=Path, default=Path("."))

    p_init = sub.add_parser("init")
    p_init.add_argument("--repo", type=Path, default=Path("."))
    p_init.add_argument("--authorize-write", action="store_true")

    args = parser.parse_args(argv)
    if args.cmd == "status":
        print(json.dumps(status_store(args.repo), indent=2))
        return 0
    if args.cmd == "stale":
        res = check_stale(args.repo)
        print(json.dumps(res, indent=2))
        return 0 if res["staleCount"] == 0 else 1
    if args.cmd == "init":
        print(json.dumps(init_store(args.repo, authorize_write=args.authorize_write), indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
