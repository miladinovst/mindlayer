#!/usr/bin/env python3
"""Generate the canonical MindLayer skill catalog JSON from skills/*/SKILL.md."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from validate_skills import parse_frontmatter

REPO_ROOT = Path(__file__).resolve().parent.parent


def build_catalog(skills_dir: Path) -> dict:
    entries = []
    for skill_dir in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            continue
        fm, _ = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
        refs = sorted(p.name for p in (skill_dir / "references").glob("*.md")) if (skill_dir / "references").exists() else []
        scripts = sorted(p.name for p in (skill_dir / "scripts").glob("*.py")) if (skill_dir / "scripts").exists() else []
        assets = sorted(p.name for p in (skill_dir / "assets").glob("*")) if (skill_dir / "assets").exists() else []
        entries.append({
            "name": fm.get("name", skill_dir.name),
            "description": fm.get("description", ""),
            "version": fm.get("metadata", {}).get("version", "0.1.0") if isinstance(fm.get("metadata"), dict) else "0.1.0",
            "license": fm.get("license", "MIT"),
            "path": f"skills/{skill_dir.name}",
            "references": refs,
            "scripts": scripts,
            "assets": assets,
        })
    return {
        "project": "MindLayer",
        "schemaVersion": "0.1.0",
        "skillCount": len(entries),
        "skills": entries,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate MindLayer skill catalog")
    parser.add_argument("--skills-dir", type=Path, default=REPO_ROOT / "skills")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "skills" / "catalog.json")
    parser.add_argument("--stdout", action="store_true")
    args = parser.parse_args(argv)

    catalog = build_catalog(args.skills_dir)
    rendered = json.dumps(catalog, indent=2) + "\n"
    if args.stdout:
        print(rendered, end="")
    else:
        args.out.write_text(rendered, encoding="utf-8")
        print(f"Wrote {args.out} ({catalog['skillCount']} skills)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
