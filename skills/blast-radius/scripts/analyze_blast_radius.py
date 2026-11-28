#!/usr/bin/env python3
"""Self-contained deterministic Blast Radius analyzer for MindLayer.

Stdlib-only. Read-only. Path-traversal safe. No network calls.
Supports two modes:
1. Graph mode (`--graph <etg.json> --nodes <node1> ...`): exact transitive impact traversal.
2. Repo scan mode (`--repo <dir> --changed <relpath> ...`): heuristic reverse-reference
   discovery across imports, routes, queues, tables, and tests.
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
EXPORT_RE = re.compile(r"""(?:export\s+(?:async\s+)?(?:function|class|const|interface|type)\s+|def\s+|class\s+)([A-Za-z_][A-Za-z0-9_]{2,})""")
COLUMN_DROP_RE = re.compile(r"""DROP\s+COLUMN\s+(?:IF\s+EXISTS\s+)?["`\[]?([A-Za-z_][A-Za-z0-9_]*)["`\]]?""", re.IGNORECASE)


def safe_resolve(root: Path, rel: str) -> Path:
    root_r = root.resolve()
    cand = (root_r / rel).resolve()
    cand.relative_to(root_r)
    return cand


def traverse_etg_impact(graph_data: dict[str, Any], changed_nodes: list[str], max_depth: int = 10) -> dict[str, Any]:
    nodes = {n["id"]: n for n in graph_data.get("nodes", [])}
    fwd: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    rev: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for e in graph_data.get("edges", []):
        fwd[e["source"]].append(e)
        rev[e["target"]].append(e)

    prop = {"AFFECTS", "PUBLISHES_TO", "WRITES_TO", "PRODUCES", "INDEXES", "REPLACES"}
    depth_map: dict[str, int] = {}
    paths: dict[str, list[str]] = {}
    q: collections.deque[tuple[str, int]] = collections.deque()

    for nid in changed_nodes:
        if nid in nodes:
            depth_map[nid] = 0
            paths[nid] = [nid]
            q.append((nid, 0))

    while q:
        curr, d = q.popleft()
        if d >= max_depth:
            continue
        for e in rev.get(curr, []):
            nxt = e["source"]
            if nxt not in depth_map:
                depth_map[nxt] = d + 1
                paths[nxt] = paths[curr] + [f"<--{e['relationship']}--", nxt]
                q.append((nxt, d + 1))
        for e in fwd.get(curr, []):
            if e["relationship"] in prop:
                nxt = e["target"]
                if nxt not in depth_map:
                    depth_map[nxt] = d + 1
                    paths[nxt] = paths[curr] + [f"--{e['relationship']}-->", nxt]
                    q.append((nxt, d + 1))

    return {
        "mode": "deterministic-etg-traversal",
        "changedNodes": [n for n in changed_nodes if n in nodes],
        "unknownOrigins": [n for n in changed_nodes if n not in nodes],
        "directImpact": sorted(n for n, d in depth_map.items() if d == 1),
        "indirectImpact": sorted(n for n, d in depth_map.items() if d > 1),
        "affectedServices": sorted(n for n, d in depth_map.items() if d >= 1 and nodes[n].get("kind") in {"service", "application", "ai-agent", "scheduled-job"}),
        "affectedInvariants": sorted(n for n, d in depth_map.items() if d >= 1 and nodes[n].get("kind") == "business-invariant"),
        "requiredTests": sorted(n for n, d in depth_map.items() if d >= 1 and nodes[n].get("kind") == "test"),
        "paths": {k: v for k, v in paths.items() if k not in changed_nodes},
        "knownGaps": graph_data.get("knownGaps", []),
    }


def scan_repo_impact(repo_root: Path, changed_rel_paths: list[str]) -> dict[str, Any]:
    root = repo_root.resolve()
    symbols: set[str] = set()
    dropped_columns: set[str] = set()
    changed_stems: set[str] = set()
    changed_set: set[str] = set()

    for rel in changed_rel_paths:
        p = safe_resolve(root, rel)
        norm = p.relative_to(root).as_posix()
        changed_set.add(norm)
        changed_stems.add(p.stem)
        if p.exists() and p.is_file():
            text = p.read_text(encoding="utf-8", errors="replace")
            for m in EXPORT_RE.finditer(text):
                symbols.add(m.group(1))
            for m in COLUMN_DROP_RE.finditer(text):
                dropped_columns.add(m.group(1))

    tokens = (symbols | dropped_columns | changed_stems) - {"index", "main", "app", "init", "test", "config"}
    direct_files: list[dict[str, Any]] = []
    related_tests: list[str] = []

    for f in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in f.parts) or not f.is_file():
            continue
        rel = f.relative_to(root).as_posix()
        if rel in changed_set:
            continue
        if f.suffix not in {".ts", ".tsx", ".js", ".py", ".cs", ".sql", ".bicep", ".tf", ".yml", ".yaml", ".json"}:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        matched = sorted(t for t in tokens if re.search(rf"\b{re.escape(t)}\b", text))
        if matched:
            entry = {"path": rel, "matchedTokens": matched[:10], "droppedColumnsReferenced": sorted(c for c in dropped_columns if c in matched)}
            if "test" in rel.lower():
                related_tests.append(rel)
            else:
                direct_files.append(entry)

    return {
        "mode": "heuristic-repo-reference-scan",
        "changedFiles": sorted(changed_set),
        "extractedSymbols": sorted(symbols),
        "droppedColumns": sorted(dropped_columns),
        "potentialImpactedFiles": direct_files,
        "relatedTests": sorted(related_tests),
        "unknowns": [
            "External repositories, runtime event subscribers, and dynamic reflection calls are not observable via local static scan.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MindLayer Blast Radius Analyzer")
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--graph", type=Path)
    parser.add_argument("--nodes", nargs="*", default=[])
    parser.add_argument("--changed", nargs="*", default=[])
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    output: dict[str, Any] = {"skill": "blast-radius", "analysisMode": "local-repository-only"}
    if args.graph:
        gdata = json.loads(args.graph.read_text(encoding="utf-8"))
        output["graphImpact"] = traverse_etg_impact(gdata, args.nodes)
    if args.changed:
        output["repoImpact"] = scan_repo_impact(args.repo, args.changed)

    if args.as_json:
        print(json.dumps(output, indent=2))
    else:
        print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
