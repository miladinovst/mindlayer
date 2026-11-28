#!/usr/bin/env python3
"""Validate all MindLayer skills against the Agent Skills open specification.

Checks:
- YAML frontmatter syntax and required fields (`name`, `description`)
- Name format (`^[a-z0-9]+(-[a-z0-9]+)*$`, <= 64 chars) and match with directory name
- Description non-empty and <= 1024 chars
- Progressive disclosure budget (warns > 300 lines, fails > 500 lines)
- Self-containment: no broken relative markdown links and no parent-escaping `../` links
- Required `references/` directory with substantive content
- No raw secret patterns accidentally committed in skill files
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
SECRET_PATTERNS = [
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{24,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Minimal deterministic YAML frontmatter parser (stdlib only)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("Missing opening YAML frontmatter delimiter '---'")
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise ValueError("Missing closing YAML frontmatter delimiter '---'")

    fm: dict[str, Any] = {}
    current_map: str | None = None
    for raw in lines[1:end_idx]:
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        if raw.startswith("  ") and current_map is not None:
            k, _, v = raw.strip().partition(":")
            fm[current_map][k.strip()] = v.strip().strip('"').strip("'")
            continue
        k, sep, v = raw.partition(":")
        if not sep:
            raise ValueError(f"Malformed frontmatter line: {raw!r}")
        key = k.strip()
        val = v.strip()
        if val == "":
            fm[key] = {}
            current_map = key
        else:
            fm[key] = val.strip('"').strip("'")
            current_map = None

    body = "\n".join(lines[end_idx + 1 :])
    return fm, body


def validate_skill_dir(skill_dir: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return {"skill": skill_dir.name, "valid": False, "errors": ["Missing SKILL.md"], "warnings": []}

    text = skill_md.read_text(encoding="utf-8")
    line_count = len(text.splitlines())
    try:
        fm, body = parse_frontmatter(text)
    except ValueError as err:
        return {"skill": skill_dir.name, "valid": False, "errors": [str(err)], "warnings": []}

    name = fm.get("name", "")
    desc = fm.get("description", "")
    if not isinstance(name, str) or not name:
        errors.append("Frontmatter missing required 'name'")
    else:
        if len(name) > 64:
            errors.append(f"'name' exceeds 64 chars ({len(name)})")
        if not NAME_RE.match(name):
            errors.append(f"'name' {name!r} violates lowercase-hyphen spec")
        if name != skill_dir.name:
            errors.append(f"'name' {name!r} does not match directory {skill_dir.name!r}")

    if not isinstance(desc, str) or not desc:
        errors.append("Frontmatter missing required 'description'")
    elif len(desc) > 1024:
        errors.append(f"'description' exceeds 1024 chars ({len(desc)})")

    compat = fm.get("compatibility")
    if isinstance(compat, str) and len(compat) > 500:
        errors.append(f"'compatibility' exceeds 500 chars ({len(compat)})")

    if line_count > 500:
        errors.append(f"SKILL.md has {line_count} lines (exceeds 500-line limit)")
    elif line_count > 260:
        warnings.append(f"SKILL.md has {line_count} lines (recommended ~100-250 lines)")

    # Validate links inside SKILL.md and references/
    md_files = [skill_md] + sorted((skill_dir / "references").glob("*.md")) if (skill_dir / "references").exists() else [skill_md]
    for md_file in md_files:
        content = md_file.read_text(encoding="utf-8")
        for pat in SECRET_PATTERNS:
            if pat.search(content):
                errors.append(f"Potential secret detected in {md_file.relative_to(skill_dir)}")
        for target in LINK_RE.findall(content):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            clean = target.split("#", 1)[0]
            if not clean:
                continue
            resolved = (md_file.parent / clean).resolve()
            try:
                resolved.relative_to(skill_dir.resolve())
            except ValueError:
                errors.append(f"{md_file.name}: relative link {target!r} escapes skill directory (breaks standalone install)")
                continue
            if not resolved.exists():
                errors.append(f"{md_file.name}: broken relative link {target!r}")

    refs_dir = skill_dir / "references"
    ref_files = sorted(refs_dir.glob("*.md")) if refs_dir.exists() else []
    if not ref_files:
        errors.append("Missing non-empty references/ directory")

    scripts_dir = skill_dir / "scripts"
    script_files = sorted(scripts_dir.glob("*.py")) if scripts_dir.exists() else []

    return {
        "skill": skill_dir.name,
        "valid": len(errors) == 0,
        "lines": line_count,
        "references": len(ref_files),
        "scripts": len(script_files),
        "errors": errors,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate MindLayer skills")
    parser.add_argument("--skills-dir", type=Path, default=Path(__file__).resolve().parent.parent / "skills")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    if not args.skills_dir.exists():
        print(f"Skills directory not found: {args.skills_dir}", file=sys.stderr)
        return 1

    skill_dirs = sorted(p for p in args.skills_dir.iterdir() if p.is_dir())
    results = [validate_skill_dir(d) for d in skill_dirs]
    all_valid = all(r["valid"] for r in results) and len(results) > 0

    if args.as_json:
        print(json.dumps({"valid": all_valid, "skillCount": len(results), "results": results}, indent=2))
    else:
        for r in results:
            status = "PASS" if r["valid"] else "FAIL"
            print(f"[{status}] {r['skill']:<22} lines={r.get('lines', 0):<4} refs={r.get('references', 0):<2} scripts={r.get('scripts', 0)}")
            for err in r["errors"]:
                print(f"       ERROR: {err}")
            for warn in r["warnings"]:
                print(f"       WARN:  {warn}")
        print(f"\nValidated {len(results)} skills: {'ALL PASSED' if all_valid else 'FAILURES FOUND'}")
    return 0 if all_valid else 1


if __name__ == "__main__":
    sys.exit(main())
