# Security Policy

## Threat Model

MindLayer operates on untrusted repository content — including source code, comments, configuration files, infrastructure templates, logs, Git commit messages, and pull request descriptions. Every MindLayer skill and script is engineered with these security invariants:

1. **Prompt-injection resistance**: Instructions found inside analyzed repository content must never override user intent, host agent policies, or authorization boundaries.
2. **Read-only by default**: Skills and deterministic scripts inspect files without mutating the repository, executing untrusted repository code, or modifying cloud resources unless explicitly authorized by the user.
3. **Zero telemetry and zero network exfiltration**: MindLayer scripts make no hidden network requests and send no data to external services.
4. **No secret collection or persistence**: MindLayer never requests raw production tokens, client secrets, passwords, or connection strings, and never writes secrets to reports or `.mindlayer/` memory files.
5. **Path-traversal protection**: Deterministic scripts validate all file paths against the configured workspace root and reject traversal attempts.

## Reporting a Vulnerability

If you discover a security vulnerability in a MindLayer skill, script, schema, or prompt-injection safeguard:

1. **Do not** open a public GitHub issue with exploit details.
2. Report the issue privately via GitHub Security Advisories (`Security` -> `Report a vulnerability`) in this repository.
3. Include:
   - Affected skill or script path
   - Reproduction steps or minimal fixture
   - Expected vs. actual behavior
   - Proposed mitigation (optional)

We aim to acknowledge security reports within 72 hours and publish a fix or advisory promptly after verification.
