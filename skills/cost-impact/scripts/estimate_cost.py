#!/usr/bin/env python3
"""Deterministic AI & Cloud Cost Amplification Analyzer for MindLayer.

Stdlib-only. Read-only. Path-traversal safe. No network calls.
NEVER invents Azure pricing.
- Counts chat-completion calls, embedding calls, and loop-amplified model calls
  across baseline (`--before`) and candidate (`--after`) directories.
- When unit prices are supplied via CLI flags, computes exact transparent Low /
  Expected / High monthly cost deltas.
- When unit prices are omitted, outputs symbolic formulas and lists missing inputs.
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

CHAT_CALL_RE = re.compile(r"""(?:chat\.completions\.create|getChatCompletions|responses\.create|invokeModel|completeChat)\s*\(""")
EMBED_CALL_RE = re.compile(r"""(?:embeddings\.create|getEmbeddings|embed_query|embed_documents|generateEmbedding)\s*\(""")
LOOP_HEADER_RE = re.compile(r"""^\s*(?:for\s*\(|for\s+[a-zA-Z_]|while\s*\(|while\s+|\.map\s*\(|Promise\.all\s*\()""")


def count_ai_calls(directory: Path) -> dict[str, Any]:
    root = directory.resolve()
    chat_calls: list[dict[str, Any]] = []
    embed_calls: list[dict[str, Any]] = []

    for f in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in f.parts) or not f.is_file():
            continue
        if f.suffix not in CODE_EXTS or "test" in f.name.lower():
            continue
        f.resolve().relative_to(root)
        rel = f.relative_to(root).as_posix()
        lines = f.read_text(encoding="utf-8", errors="replace").splitlines()

        for idx, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped.startswith(("//", "#", "*")):
                continue
            preceding = lines[max(0, idx - 6) : idx - 1]
            in_loop = any(LOOP_HEADER_RE.search(p) for p in preceding)
            if CHAT_CALL_RE.search(line):
                chat_calls.append({"path": rel, "line": idx, "inLoop": in_loop, "snippet": stripped[:100]})
            if EMBED_CALL_RE.search(line):
                embed_calls.append({"path": rel, "line": idx, "inLoop": in_loop, "snippet": stripped[:100]})

    return {
        "chatCallSites": chat_calls,
        "embedCallSites": embed_calls,
        "chatCallsPerRequestMin": len(chat_calls),
        "embedCallsPerRequestMin": len(embed_calls),
        "loopAmplifiedChatCalls": sum(1 for c in chat_calls if c["inLoop"]),
        "loopAmplifiedEmbedCalls": sum(1 for c in embed_calls if c["inLoop"]),
    }


def analyze_cost_impact(
    before_dir: Path,
    after_dir: Path,
    loop_multiplier: int = 5,
    tokens_in: int = 1200,
    tokens_out: int = 350,
    tokens_embed: int = 500,
    req_low: int = 10_000,
    req_expected: int = 100_000,
    req_high: int = 500_000,
    price_in_1m: float | None = None,
    price_out_1m: float | None = None,
    price_embed_1m: float | None = None,
    region: str = "unspecified",
    currency: str = "USD",
) -> dict[str, Any]:
    b = count_ai_calls(before_dir)
    a = count_ai_calls(after_dir)

    def eff_calls(sites: list[dict[str, Any]]) -> int:
        return sum(loop_multiplier if s["inLoop"] else 1 for s in sites)

    b_chat = eff_calls(b["chatCallSites"])
    a_chat = eff_calls(a["chatCallSites"])
    b_emb = eff_calls(b["embedCallSites"])
    a_emb = eff_calls(a["embedCallSites"])

    delta_chat = a_chat - b_chat
    delta_emb = a_emb - b_emb

    findings: list[dict[str, Any]] = []
    fnum = 1
    if delta_chat > 0 or delta_emb > 0:
        evidence = []
        for s in a["chatCallSites"]:
            evidence.append({
                "type": "source-code",
                "locator": s["path"],
                "path": s["path"],
                "lineStart": s["line"],
                "lineEnd": s["line"],
                "observation": f"Chat model call site (inLoop={s['inLoop']}): {s['snippet']}",
                "method": "deterministic-script",
            })
        for s in a["embedCallSites"]:
            evidence.append({
                "type": "source-code",
                "locator": s["path"],
                "path": s["path"],
                "lineStart": s["line"],
                "lineEnd": s["line"],
                "observation": f"Embedding call site (inLoop={s['inLoop']}): {s['snippet']}",
                "method": "deterministic-script",
            })
        findings.append({
            "id": f"ML-COST-{fnum:03d}",
            "type": "ai-call-amplification",
            "title": f"Proposed change adds +{delta_chat} chat call(s) and +{delta_emb} embedding call(s) per request (assuming loop N={loop_multiplier})",
            "severity": "high" if (delta_chat >= 2 or a["loopAmplifiedChatCalls"] > 0 or a["loopAmplifiedEmbedCalls"] > 0) else "medium",
            "status": "VERIFIED",
            "skill": "cost-impact",
            "affectedComponents": sorted({e["path"] for e in evidence}),
            "evidence": evidence,
            "explanation": f"Effective model calls per request rose from baseline ({b_chat} chat, {b_emb} embed) to proposed ({a_chat} chat, {a_emb} embed).",
            "operationalImpact": "Direct linear or multiplicative increase in monthly Azure OpenAI / Foundry token spend and tail latency.",
            "remediation": "Cache reusable embeddings, batch per-chunk evaluations into a single prompt or semantic ranker, and bound agent retry/reflection loops.",
            "verification": "Measure actual token usage per request in staging telemetry and re-run scripts/estimate_cost.py after optimization.",
            "limitations": ["Static call-site count assumes loop multiplier N={} unless runtime traces are supplied.".format(loop_multiplier)],
        })

    pricing_complete = price_in_1m is not None and price_out_1m is not None and price_embed_1m is not None
    scenarios: dict[str, Any] = {}
    missing_inputs: list[str] = []

    if pricing_complete:
        def monthly_cost(reqs: int, chats: int, embeds: int) -> float:
            c_in = (reqs * chats * tokens_in / 1_000_000.0) * price_in_1m
            c_out = (reqs * chats * tokens_out / 1_000_000.0) * price_out_1m
            c_emb = (reqs * embeds * tokens_embed / 1_000_000.0) * price_embed_1m
            return round(c_in + c_out + c_emb, 2)

        for label, reqs in (("low", req_low), ("expected", req_expected), ("high", req_high)):
            bc = monthly_cost(reqs, b_chat, b_emb)
            ac = monthly_cost(reqs, a_chat, a_emb)
            scenarios[label] = {
                "monthlyRequests": reqs,
                "baselineCost": bc,
                "proposedCost": ac,
                "monthlyDelta": round(ac - bc, 2),
                "currency": currency,
            }
    else:
        if price_in_1m is None:
            missing_inputs.append("price_input_per_1m (verified unit price per 1M input tokens)")
        if price_out_1m is None:
            missing_inputs.append("price_output_per_1m (verified unit price per 1M output tokens)")
        if price_embed_1m is None:
            missing_inputs.append("price_embed_per_1m (verified unit price per 1M embedding tokens)")

    symbolic_formula = (
        f"MonthlyDelta = R * (({delta_chat} * {tokens_in}/1e6) * P_in + "
        f"({delta_chat} * {tokens_out}/1e6) * P_out + "
        f"({delta_emb} * {tokens_embed}/1e6) * P_embed)"
    )

    return {
        "schemaVersion": "0.1.0",
        "skill": "cost-impact",
        "analysisMode": "local-repository-only",
        "pricingBasis": "user-supplied" if pricing_complete else "symbolic-only",
        "region": region,
        "currency": currency,
        "assumptions": {
            "loopMultiplier": loop_multiplier,
            "avgInputTokensPerChatCall": tokens_in,
            "avgOutputTokensPerChatCall": tokens_out,
            "avgTokensPerEmbeddingCall": tokens_embed,
        },
        "consumption": {
            "baseline": {"chatCalls": b_chat, "embeddingCalls": b_emb},
            "proposed": {"chatCalls": a_chat, "embeddingCalls": a_emb},
            "delta": {"chatCalls": delta_chat, "embeddingCalls": delta_emb},
        },
        "symbolicFormula": symbolic_formula,
        "missingPricingInputs": missing_inputs,
        "scenarios": scenarios,
        "recommendation": "ADDITIONAL_VERIFICATION_REQUIRED" if findings else "NO_ISSUES_DETECTED",
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MindLayer Cost Impact Analyzer")
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--loop-multiplier", type=int, default=5)
    parser.add_argument("--tokens-in", type=int, default=1200)
    parser.add_argument("--tokens-out", type=int, default=350)
    parser.add_argument("--tokens-embed", type=int, default=500)
    parser.add_argument("--requests-low", type=int, default=10_000)
    parser.add_argument("--requests-expected", type=int, default=100_000)
    parser.add_argument("--requests-high", type=int, default=500_000)
    parser.add_argument("--price-input-per-1m", type=float, default=None)
    parser.add_argument("--price-output-per-1m", type=float, default=None)
    parser.add_argument("--price-embed-per-1m", type=float, default=None)
    parser.add_argument("--region", default="unspecified")
    parser.add_argument("--currency", default="USD")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    res = analyze_cost_impact(
        args.before,
        args.after,
        loop_multiplier=args.loop_multiplier,
        tokens_in=args.tokens_in,
        tokens_out=args.tokens_out,
        tokens_embed=args.tokens_embed,
        req_low=args.requests_low,
        req_expected=args.requests_expected,
        req_high=args.requests_high,
        price_in_1m=args.price_input_per_1m,
        price_out_1m=args.price_output_per_1m,
        price_embed_1m=args.price_embed_per_1m,
        region=args.region,
        currency=args.currency,
    )
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
