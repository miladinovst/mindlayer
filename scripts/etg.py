#!/usr/bin/env python3
"""MindLayer Engineering Truth Graph (ETG) deterministic engine.

Zero external dependencies (Python 3 standard library only).
Read-only by default. Validates paths against workspace traversal.

Supports:
- Graph loading (JSON and JSONL edge streams) and schema validation
- Direct, indirect, reverse, and cross-service dependency traversal
- Cycle detection (Tarjan/DFS)
- Transitive blast-radius impact analysis
- Evidence inspection and SHA-256 stale-evidence detection
- Before-and-after graph comparison (added/removed/changed nodes & edges)
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

VALID_NODE_KINDS = {
    "application", "service", "module", "function", "api-endpoint", "api-contract",
    "infrastructure-resource", "database", "database-schema", "data-partition",
    "message-queue", "event-publisher", "event-consumer", "scheduled-job",
    "environment-variable", "configuration-value", "managed-identity",
    "service-principal", "role-assignment", "permission", "secret-reference",
    "deployment-environment", "ci-cd-pipeline", "ai-model-deployment",
    "ai-agent", "agent-tool", "prompt", "vector-index", "embedding-model",
    "business-invariant", "test", "incident", "architectural-decision",
}

VALID_RELATIONSHIPS = {
    "CALLS", "DEPENDS_ON", "READS_FROM", "WRITES_TO", "PUBLISHES_TO",
    "SUBSCRIBES_TO", "AUTHENTICATES_WITH", "AUTHORIZED_BY", "CONFIGURED_BY",
    "DEPLOYED_TO", "DEPLOYED_BY", "PROTECTED_BY", "IMPLEMENTS", "VALIDATED_BY",
    "CONSUMES", "PRODUCES", "INDEXES", "RETRIEVES_FROM", "USES_MODEL",
    "VIOLATES", "AFFECTS", "REPLACES",
}

VALID_STATUSES = {"VERIFIED", "INFERRED", "UNVERIFIED", "STALE", "CONTRADICTED"}


def resolve_safe_path(root: Path, rel_path: str) -> Path:
    """Resolve a path strictly inside root, rejecting path traversal."""
    root_resolved = root.resolve()
    candidate = (root_resolved / rel_path).resolve()
    try:
        candidate.relative_to(root_resolved)
    except ValueError as exc:
        raise ValueError(f"Path traversal rejected: {rel_path!r} escapes {root_resolved}") from exc
    return candidate


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class EngineeringTruthGraph:
    """In-memory representation of a MindLayer Engineering Truth Graph."""

    def __init__(self, data: dict[str, Any]) -> None:
        self.raw = data
        self.nodes: dict[str, dict[str, Any]] = {}
        self.edges: list[dict[str, Any]] = []
        self.forward: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
        self.reverse: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)

        for node in data.get("nodes", []):
            self.nodes[node["id"]] = node
        for edge in data.get("edges", []):
            self.edges.append(edge)
            self.forward[edge["source"]].append(edge)
            self.reverse[edge["target"]].append(edge)

    @classmethod
    def from_file(cls, path: Path) -> "EngineeringTruthGraph":
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".jsonl":
            nodes: dict[str, dict[str, Any]] = {}
            edges: list[dict[str, Any]] = []
            for idx, line in enumerate(text.splitlines(), start=1):
                stripped = line.strip()
                if not stripped:
                    continue
                record = json.loads(stripped)
                if "relationship" in record:
                    edges.append(record)
                    for endpoint in (record["source"], record["target"]):
                        if endpoint not in nodes:
                            kind = endpoint.split(":", 1)[0] if ":" in endpoint else "service"
                            nodes[endpoint] = {
                                "id": endpoint,
                                "kind": kind if kind in VALID_NODE_KINDS else "service",
                                "name": endpoint.split(":", 1)[-1],
                                "status": record.get("status", "INFERRED"),
                            }
                elif "id" in record and "kind" in record:
                    nodes[record["id"]] = record
                else:
                    raise ValueError(f"Unrecognized JSONL record at line {idx}")
            data = {
                "schemaVersion": "0.1.0",
                "repository": {"name": path.stem, "partial": True},
                "generatedAt": "1970-01-01T00:00:00Z",
                "nodes": list(nodes.values()),
                "edges": edges,
            }
            return cls(data)
        return cls(json.loads(text))

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not isinstance(self.raw.get("nodes"), list):
            errors.append("Missing or invalid 'nodes' list.")
        if not isinstance(self.raw.get("edges"), list):
            errors.append("Missing or invalid 'edges' list.")

        seen_nodes: set[str] = set()
        for idx, node in enumerate(self.raw.get("nodes", [])):
            nid = node.get("id")
            if not nid or ":" not in nid:
                errors.append(f"nodes[{idx}]: invalid id {nid!r} (expected '<kind>:<name>')")
            elif nid in seen_nodes:
                errors.append(f"nodes[{idx}]: duplicate node id {nid!r}")
            seen_nodes.add(nid)
            if node.get("kind") not in VALID_NODE_KINDS:
                errors.append(f"nodes[{idx}]: unsupported kind {node.get('kind')!r}")
            if node.get("status") not in VALID_STATUSES:
                errors.append(f"nodes[{idx}]: invalid status {node.get('status')!r}")

        for idx, edge in enumerate(self.edges):
            src = edge.get("source")
            tgt = edge.get("target")
            rel = edge.get("relationship")
            status = edge.get("status")
            ev = edge.get("evidence")
            if src not in seen_nodes:
                errors.append(f"edges[{idx}]: source {src!r} not declared in nodes")
            if tgt not in seen_nodes:
                errors.append(f"edges[{idx}]: target {tgt!r} not declared in nodes")
            if rel not in VALID_RELATIONSHIPS:
                errors.append(f"edges[{idx}]: unsupported relationship {rel!r}")
            if status not in VALID_STATUSES:
                errors.append(f"edges[{idx}]: invalid status {status!r}")
            if not isinstance(ev, list) or len(ev) == 0:
                errors.append(f"edges[{idx}]: every edge must include at least one evidence record")
            else:
                for eidx, item in enumerate(ev):
                    if not item.get("locator") and not item.get("path"):
                        errors.append(f"edges[{idx}].evidence[{eidx}]: missing locator/path")
                    if not item.get("observation"):
                        errors.append(f"edges[{idx}].evidence[{eidx}]: missing observation")
        return errors

    def direct_dependencies(self, node_id: str) -> list[dict[str, Any]]:
        return list(self.forward.get(node_id, []))

    def reverse_dependencies(self, node_id: str) -> list[dict[str, Any]]:
        return list(self.reverse.get(node_id, []))

    def transitive_dependencies(self, node_id: str, max_depth: int = 10) -> dict[str, Any]:
        """BFS forward traversal returning direct and indirect targets with shortest paths."""
        visited: dict[str, list[str]] = {node_id: [node_id]}
        queue: collections.deque[tuple[str, int]] = collections.deque([(node_id, 0)])
        direct: list[str] = []
        indirect: list[str] = []

        while queue:
            current, depth = queue.popleft()
            if depth >= max_depth:
                continue
            for edge in self.forward.get(current, []):
                nxt = edge["target"]
                if nxt not in visited:
                    visited[nxt] = visited[current] + [f"--{edge['relationship']}-->", nxt]
                    if depth == 0:
                        direct.append(nxt)
                    else:
                        indirect.append(nxt)
                    queue.append((nxt, depth + 1))

        return {
            "origin": node_id,
            "direct": sorted(direct),
            "indirect": sorted(indirect),
            "paths": {k: v for k, v in visited.items() if k != node_id},
        }

    def transitive_impact(self, changed_nodes: list[str], max_depth: int = 10) -> dict[str, Any]:
        """Traverse reverse + AFFECTS/PUBLISHES_TO impact from a set of changed nodes.

        A change to node X affects:
        - Any node Y that depends on/calls/reads/consumes/subscribes to X (reverse edge Y -> X)
        - Any node Z that X explicitly AFFECTS or PUBLISHES_TO or WRITES_TO or PRODUCES (forward propagation)
        """
        propagating_forward = {"AFFECTS", "PUBLISHES_TO", "WRITES_TO", "PRODUCES", "INDEXES", "REPLACES"}
        visited_depth: dict[str, int] = {}
        paths: dict[str, list[str]] = {}
        queue: collections.deque[tuple[str, int]] = collections.deque()

        for origin in changed_nodes:
            if origin in self.nodes:
                visited_depth[origin] = 0
                paths[origin] = [origin]
                queue.append((origin, 0))

        while queue:
            current, depth = queue.popleft()
            if depth >= max_depth:
                continue
            # Reverse edges: callers / consumers / dependents of `current`
            for edge in self.reverse.get(current, []):
                affected = edge["source"]
                if affected not in visited_depth:
                    visited_depth[affected] = depth + 1
                    paths[affected] = paths[current] + [f"<--{edge['relationship']}--", affected]
                    queue.append((affected, depth + 1))
            # Forward data/event propagation edges
            for edge in self.forward.get(current, []):
                if edge["relationship"] in propagating_forward:
                    affected = edge["target"]
                    if affected not in visited_depth:
                        visited_depth[affected] = depth + 1
                        paths[affected] = paths[current] + [f"--{edge['relationship']}-->", affected]
                        queue.append((affected, depth + 1))

        direct_impact = sorted(n for n, d in visited_depth.items() if d == 1)
        indirect_impact = sorted(n for n, d in visited_depth.items() if d > 1)
        affected_services = sorted(
            n for n, d in visited_depth.items()
            if d >= 1 and self.nodes.get(n, {}).get("kind") in {"service", "application", "ai-agent", "scheduled-job"}
        )
        affected_invariants = sorted(
            n for n, d in visited_depth.items()
            if d >= 1 and self.nodes.get(n, {}).get("kind") == "business-invariant"
        )
        required_tests = sorted(
            n for n, d in visited_depth.items()
            if d >= 1 and self.nodes.get(n, {}).get("kind") == "test"
        )
        return {
            "changedNodes": [n for n in changed_nodes if n in self.nodes],
            "unknownOrigins": [n for n in changed_nodes if n not in self.nodes],
            "directImpact": direct_impact,
            "indirectImpact": indirect_impact,
            "affectedServices": affected_services,
            "affectedInvariants": affected_invariants,
            "requiredTests": required_tests,
            "paths": {k: v for k, v in paths.items() if k not in changed_nodes},
        }

    def find_paths(self, start: str, end: str, max_depth: int = 8) -> list[list[dict[str, Any]]]:
        """Find all simple directed paths from start to end up to max_depth."""
        results: list[list[dict[str, Any]]] = []

        def dfs(curr: str, visited: set[str], acc: list[dict[str, Any]]) -> None:
            if len(acc) > max_depth:
                return
            if curr == end and acc:
                results.append(list(acc))
                return
            for edge in self.forward.get(curr, []):
                nxt = edge["target"]
                if nxt not in visited:
                    visited.add(nxt)
                    acc.append(edge)
                    dfs(nxt, visited, acc)
                    acc.pop()
                    visited.remove(nxt)

        if start in self.nodes and end in self.nodes:
            dfs(start, {start}, [])
        return results

    def detect_cycles(self) -> list[list[str]]:
        """Detect directed cycles using DFS."""
        WHITE, GRAY, BLACK = 0, 1, 2
        color: dict[str, int] = {n: WHITE for n in self.nodes}
        stack: list[str] = []
        cycles: list[list[str]] = []
        seen_signatures: set[tuple[str, ...]] = set()

        def dfs(node: str) -> None:
            color[node] = GRAY
            stack.append(node)
            for edge in self.forward.get(node, []):
                nxt = edge["target"]
                if nxt not in color:
                    continue
                if color[nxt] == GRAY:
                    idx = stack.index(nxt)
                    cycle = stack[idx:] + [nxt]
                    canon = tuple(sorted(set(cycle)))
                    if canon not in seen_signatures:
                        seen_signatures.add(canon)
                        cycles.append(cycle)
                elif color[nxt] == WHITE:
                    dfs(nxt)
            stack.pop()
            color[node] = BLACK

        for n in sorted(self.nodes):
            if color[n] == WHITE:
                dfs(n)
        return cycles

    def check_stale_evidence(self, repo_root: Path) -> list[dict[str, Any]]:
        """Identify evidence records whose referenced file is missing, truncated, or hash-mismatched."""
        stale: list[dict[str, Any]] = []

        def inspect_ev(owner: str, ev: dict[str, Any]) -> None:
            rel = ev.get("path") or ev.get("locator", "")
            if rel.startswith(("http://", "https://", "azure://", "arm://")):
                return
            try:
                target = resolve_safe_path(repo_root, rel)
            except ValueError as err:
                stale.append({"owner": owner, "locator": rel, "reason": str(err)})
                return
            if not target.exists():
                stale.append({"owner": owner, "locator": rel, "reason": "referenced-file-missing"})
                return
            expected_sha = ev.get("contentSha256")
            if expected_sha:
                actual_sha = sha256_file(target)
                if actual_sha != expected_sha:
                    stale.append({
                        "owner": owner,
                        "locator": rel,
                        "reason": "content-hash-changed",
                        "expectedSha256": expected_sha,
                        "actualSha256": actual_sha,
                    })
            line_end = ev.get("lineEnd")
            if isinstance(line_end, int):
                line_count = len(target.read_text(encoding="utf-8", errors="replace").splitlines())
                if line_end > line_count:
                    stale.append({
                        "owner": owner,
                        "locator": rel,
                        "reason": f"lineEnd ({line_end}) exceeds file line count ({line_count})",
                    })

        for nid, node in self.nodes.items():
            for ev in node.get("evidence", []):
                inspect_ev(nid, ev)
        for edge in self.edges:
            owner = f"{edge['source']} -[{edge['relationship']}]-> {edge['target']}"
            for ev in edge.get("evidence", []):
                inspect_ev(owner, ev)
        return stale

    @staticmethod
    def diff(before: "EngineeringTruthGraph", after: "EngineeringTruthGraph") -> dict[str, Any]:
        """Compare two ETG snapshots and report structural and status deltas."""
        before_nodes = set(before.nodes.keys())
        after_nodes = set(after.nodes.keys())

        def edge_key(e: dict[str, Any]) -> tuple[str, str, str]:
            return (e["source"], e["relationship"], e["target"])

        before_edges = {edge_key(e): e for e in before.edges}
        after_edges = {edge_key(e): e for e in after.edges}

        changed_edge_status = []
        for k in sorted(set(before_edges) & set(after_edges)):
            if before_edges[k]["status"] != after_edges[k]["status"]:
                changed_edge_status.append({
                    "edge": f"{k[0]} -[{k[1]}]-> {k[2]}",
                    "beforeStatus": before_edges[k]["status"],
                    "afterStatus": after_edges[k]["status"],
                })

        return {
            "addedNodes": sorted(after_nodes - before_nodes),
            "removedNodes": sorted(before_nodes - after_nodes),
            "addedEdges": [f"{k[0]} -[{k[1]}]-> {k[2]}" for k in sorted(set(after_edges) - set(before_edges))],
            "removedEdges": [f"{k[0]} -[{k[1]}]-> {k[2]}" for k in sorted(set(before_edges) - set(after_edges))],
            "changedEdgeStatus": changed_edge_status,
        }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="MindLayer Engineering Truth Graph (ETG) CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate an ETG JSON/JSONL file")
    p_val.add_argument("graph", type=Path)

    p_imp = sub.add_parser("impact", help="Compute transitive blast-radius impact for changed node IDs")
    p_imp.add_argument("graph", type=Path)
    p_imp.add_argument("--nodes", nargs="+", required=True)
    p_imp.add_argument("--max-depth", type=int, default=10)

    p_deps = sub.add_parser("deps", help="Show direct, indirect, and reverse dependencies for a node")
    p_deps.add_argument("graph", type=Path)
    p_deps.add_argument("--node", required=True)

    p_path = sub.add_parser("paths", help="Find directed paths between two nodes")
    p_path.add_argument("graph", type=Path)
    p_path.add_argument("--from", dest="start", required=True)
    p_path.add_argument("--to", dest="end", required=True)

    p_cyc = sub.add_parser("cycles", help="Detect circular dependencies")
    p_cyc.add_argument("graph", type=Path)

    p_stale = sub.add_parser("stale", help="Check for stale or missing evidence files")
    p_stale.add_argument("graph", type=Path)
    p_stale.add_argument("--repo", type=Path, default=Path("."))

    p_diff = sub.add_parser("diff", help="Compare before and after ETG snapshots")
    p_diff.add_argument("before", type=Path)
    p_diff.add_argument("after", type=Path)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "diff":
        g_before = EngineeringTruthGraph.from_file(args.before)
        g_after = EngineeringTruthGraph.from_file(args.after)
        print(json.dumps(EngineeringTruthGraph.diff(g_before, g_after), indent=2))
        return 0

    graph = EngineeringTruthGraph.from_file(args.graph)
    if args.command == "validate":
        errors = graph.validate()
        print(json.dumps({"valid": len(errors) == 0, "nodeCount": len(graph.nodes), "edgeCount": len(graph.edges), "errors": errors}, indent=2))
        return 0 if not errors else 1
    if args.command == "impact":
        print(json.dumps(graph.transitive_impact(args.nodes, max_depth=args.max_depth), indent=2))
        return 0
    if args.command == "deps":
        res = {
            "forward": graph.transitive_dependencies(args.node),
            "reverseDirect": [e["source"] for e in graph.reverse_dependencies(args.node)],
        }
        print(json.dumps(res, indent=2))
        return 0
    if args.command == "paths":
        paths = graph.find_paths(args.start, args.end)
        formatted = [[f"{e['source']} -[{e['relationship']}]-> {e['target']}" for e in p] for p in paths]
        print(json.dumps({"from": args.start, "to": args.end, "pathCount": len(formatted), "paths": formatted}, indent=2))
        return 0
    if args.command == "cycles":
        cycles = graph.detect_cycles()
        print(json.dumps({"cycleCount": len(cycles), "cycles": cycles}, indent=2))
        return 0
    if args.command == "stale":
        stale = graph.check_stale_evidence(args.repo)
        print(json.dumps({"staleCount": len(stale), "items": stale}, indent=2))
        return 0 if not stale else 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
