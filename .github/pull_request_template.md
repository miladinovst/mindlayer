## Summary

<!-- Describe what engineering problem this change addresses and which skills, schemas, scripts, or evals are affected. -->

## Verification Evidence

- [ ] `python scripts/validate_skills.py` passed
- [ ] `python scripts/validate_schemas.py` passed
- [ ] `python -m unittest discover -s tests -v` passed
- [ ] `python evals/run_deterministic_bench.py` passed
- [ ] Negative / false-positive test coverage added for any new detection logic
- [ ] No secrets, fabricated pricing, or unverified compatibility claims introduced

## Known Limitations

<!-- State what remains unverified or out of scope. -->
