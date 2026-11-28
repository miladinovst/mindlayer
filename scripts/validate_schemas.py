#!/usr/bin/env python3
"""Deterministic JSON Schema and instance validator for MindLayer (stdlib only).

Validates:
1. All files under `schemas/*.schema.json` are valid JSON with required JSON Schema metadata.
2. Any JSON instance passed via `--validate <schema_name> <instance.json>` conforms to the
   structural constraints (required keys, types, enums, patterns, minItems, additionalProperties, $ref).
3. All `expected-finding.json` files under `examples/` conform to `finding.schema.json`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = REPO_ROOT / "schemas"


def load_schemas(schemas_dir: Path = SCHEMAS_DIR) -> dict[str, dict[str, Any]]:
    schemas: dict[str, dict[str, Any]] = {}
    for path in sorted(schemas_dir.glob("*.schema.json")):
        schemas[path.name] = json.loads(path.read_text(encoding="utf-8"))
    return schemas


def _check_type(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return True


def validate_instance(
    instance: Any,
    schema: dict[str, Any],
    all_schemas: dict[str, dict[str, Any]],
    path: str = "$",
) -> list[str]:
    errors: list[str] = []
    if "$ref" in schema:
        ref_name = schema["$ref"]
        if ref_name not in all_schemas:
            return [f"{path}: unresolved $ref {ref_name!r}"]
        return validate_instance(instance, all_schemas[ref_name], all_schemas, path)

    expected_type = schema.get("type")
    if expected_type and not _check_type(instance, expected_type):
        return [f"{path}: expected type {expected_type!r}, got {type(instance).__name__}"]

    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: value {instance!r} not in enum {schema['enum']}")

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: string shorter than minLength {schema['minLength']}")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(f"{path}: string exceeds maxLength {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            errors.append(f"{path}: string {instance!r} does not match pattern {schema['pattern']!r}")

    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{path}: value {instance} < minimum {schema['minimum']}")

    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: array has {len(instance)} items, minItems is {schema['minItems']}")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(instance):
                errors.extend(validate_instance(item, item_schema, all_schemas, f"{path}[{idx}]"))

    if isinstance(instance, dict):
        for req in schema.get("required", []):
            if req not in instance:
                errors.append(f"{path}: missing required property {req!r}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in instance:
                if key not in props:
                    errors.append(f"{path}: unexpected additional property {key!r}")
        for key, val in instance.items():
            if key in props:
                errors.extend(validate_instance(val, props[key], all_schemas, f"{path}.{key}"))

    return errors


def validate_all_schemas(schemas_dir: Path = SCHEMAS_DIR) -> tuple[bool, list[str]]:
    errors: list[str] = []
    expected_files = [
        "evidence.schema.json",
        "finding.schema.json",
        "graph.schema.json",
        "contract.schema.json",
        "invariant.schema.json",
        "report.schema.json",
    ]
    for name in expected_files:
        p = schemas_dir / name
        if not p.exists():
            errors.append(f"Missing required schema file: {name}")
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{name}: invalid JSON ({exc})")
            continue
        for meta in ("$schema", "$id", "title", "type"):
            if meta not in data:
                errors.append(f"{name}: missing schema metadata key {meta!r}")

    schemas = load_schemas(schemas_dir)
    # Also validate any expected-finding.json files under examples/
    examples_dir = schemas_dir.parent / "examples"
    if examples_dir.exists() and "finding.schema.json" in schemas:
        for ef in sorted(examples_dir.rglob("expected-finding.json")):
            payload = json.loads(ef.read_text(encoding="utf-8"))
            items = payload if isinstance(payload, list) else [payload]
            for idx, item in enumerate(items):
                errs = validate_instance(item, schemas["finding.schema.json"], schemas, f"{ef.relative_to(schemas_dir.parent)}[{idx}]")
                errors.extend(errs)
    return len(errors) == 0, errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate MindLayer JSON schemas and instances")
    parser.add_argument("--schemas-dir", type=Path, default=SCHEMAS_DIR)
    parser.add_argument("--validate", nargs=2, metavar=("SCHEMA_NAME", "INSTANCE_JSON"))
    args = parser.parse_args(argv)

    if args.validate:
        schema_name, instance_path = args.validate
        schemas = load_schemas(args.schemas_dir)
        if schema_name not in schemas:
            print(f"Unknown schema: {schema_name}", file=sys.stderr)
            return 1
        instance = json.loads(Path(instance_path).read_text(encoding="utf-8"))
        errs = validate_instance(instance, schemas[schema_name], schemas)
        print(json.dumps({"valid": len(errs) == 0, "errors": errs}, indent=2))
        return 0 if not errs else 1

    ok, errors = validate_all_schemas(args.schemas_dir)
    if ok:
        print(f"Validated all MindLayer schemas in {args.schemas_dir}: ALL PASSED")
        return 0
    for err in errors:
        print(f"ERROR: {err}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
