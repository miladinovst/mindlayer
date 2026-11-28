# Contributing to MindLayer

Thank you for contributing to **MindLayer** — open-source engineering intelligence for AI coding agents.

## Core Principles

1. **Evidence over speculation**: Every new check, reference, or script must distinguish `VERIFIED`, `INFERRED`, `UNVERIFIED`, `STALE`, and `CONTRADICTED` states.
2. **False-positive prevention is first-class**: Every new detection capability must include at least one negative (healthy-system) test case.
3. **Self-contained skills**: Each directory under `skills/<skill-name>/` must work when installed independently without breaking relative links.
4. **Minimal dependencies**: Deterministic scripts must use the Python 3 standard library unless a dependency is strictly necessary for correctness.
5. **Honest claims**: Never fabricate benchmarks, compatibility claims, pricing, or SDK APIs.

## Local Development Workflow

```bash
# 1. Validate all 12 skills against the Agent Skills specification
python scripts/validate_skills.py

# 2. Validate all JSON schemas and sample instances
python scripts/validate_schemas.py

# 3. Run the full deterministic test suite
python -m unittest discover -s tests -v

# 4. Run deterministic MindLayer Bench validation
python evals/run_deterministic_bench.py

# 5. Regenerate the skill catalog
python scripts/generate_catalog.py
```

## Adding or Improving a Skill

See [docs/skill-authoring.md](docs/skill-authoring.md) for the complete authoring specification, including frontmatter rules, progressive disclosure limits, reference file structure, and script security requirements.

## Pull Request Checklist

- [ ] `python scripts/validate_skills.py` passes with zero errors
- [ ] `python scripts/validate_schemas.py` passes with zero errors
- [ ] `python -m unittest discover -s tests -v` passes
- [ ] New detection rules include both positive and false-positive test cases
- [ ] Official Microsoft or third-party claims include verified source URLs and check dates
