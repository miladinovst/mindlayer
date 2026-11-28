#!/usr/bin/env python3
"""Build or verify self-contained distributable packages for each MindLayer skill.

When `--verify` is passed, copies each skill directory into an isolated temporary directory
and runs `validate_skill_dir` on the isolated copy to prove standalone installability.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

from validate_skills import validate_skill_dir

REPO_ROOT = Path(__file__).resolve().parent.parent


def verify_standalone(skills_dir: Path) -> bool:
    all_ok = True
    skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir())
    with tempfile.TemporaryDirectory(prefix="mindlayer_pkg_") as tmp:
        tmp_root = Path(tmp)
        for skill_dir in skill_dirs:
            isolated = tmp_root / skill_dir.name
            shutil.copytree(skill_dir, isolated, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            result = validate_skill_dir(isolated)
            if not result["valid"]:
                all_ok = False
                print(f"[FAIL] standalone {skill_dir.name}: {result['errors']}", file=sys.stderr)
            else:
                print(f"[PASS] standalone {skill_dir.name} (refs={result['references']}, scripts={result['scripts']})")
    return all_ok


def build_zips(skills_dir: Path, dist_dir: Path) -> int:
    dist_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for skill_dir in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
        zip_path = dist_dir / f"mindlayer-{skill_dir.name}.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for file_path in sorted(skill_dir.rglob("*")):
                if file_path.is_file() and "__pycache__" not in file_path.parts and file_path.suffix != ".pyc":
                    arcname = Path(skill_dir.name) / file_path.relative_to(skill_dir)
                    zf.write(file_path, arcname.as_posix())
        count += 1
    print(f"Built {count} skill packages in {dist_dir}")
    return count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build or verify standalone MindLayer skill packages")
    parser.add_argument("--skills-dir", type=Path, default=REPO_ROOT / "skills")
    parser.add_argument("--dist-dir", type=Path, default=REPO_ROOT / "dist")
    parser.add_argument("--verify", action="store_true", help="Verify each skill in an isolated directory")
    args = parser.parse_args(argv)

    if args.verify:
        return 0 if verify_standalone(args.skills_dir) else 1
    if not verify_standalone(args.skills_dir):
        return 1
    build_zips(args.skills_dir, args.dist_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
