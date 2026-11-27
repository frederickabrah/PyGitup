# AGENTS.md — PyGitUp

Short instructions for AI agents working in this repository.

## What PyGitUp is

A Python CLI/TUI for GitHub automation: Git operations, GitHub API workflows,
encrypted credential profiles, pre-commit secret scanning, SAST/SBOM/dependency
auditing, offline queue, and AI-assisted commits/issues/releases/workflows.

## Build and verify

```bash
pip install -r requirements.txt
python -m pytest -q
ruff check --select F821,F811 pygitup tests
python -m py_compile $(find pygitup -name '*.py')
```

## Safety invariants — do not violate

1. Never place a token in a URL, argv, log, prompt, or `.git/config`.
   Use `pygitup.utils.git_auth.run_git_with_token()`.
2. Secrets must be redacted at every AI egress point via
   `pygitup.utils.ai_validator.sanitize_for_ai()`.
3. Security scanners fail closed. An exception is a failed scan, not zero findings.
4. Destructive GitHub/social/file/shell tools require explicit `confirmed=True`
   only after user approval. Do not weaken the allowlists in
   `pygitup/utils/agent_tools.py`.
5. `load_config(decrypt=False)` exists for local-only modes. Do not reintroduce
   a credential prompt before local scans or help/manual.
6. Writes to profiles, token tracking, and the offline queue must be atomic with
   `0o600` permissions.

## Layout

- `pygitup/main.py` — mode dispatch and credential gating.
- `pygitup/core/config.py` — encrypted profiles and master-key cache.
- `pygitup/github/api.py` — authenticated GitHub requests, retries, rate limits.
- `pygitup/utils/security_enhanced.py` — SAST, secret scanning, audit log.
- `pygitup/utils/agent_tools.py` — internal agent tool schemas and allowlists.
- `pygitup/utils/git_auth.py` — GIT_ASKPASS credential transport.
- `TRENDS.md`, `FEATURE-BACKLOG.md`, `.trends/` — trend intelligence memory.

## Before adding a feature

Check `FEATURE-BACKLOG.md`. If it is agent-facing, it must ship with a typed
interface, stable JSON or tool schema, explicit read/write classification, and
an eval. Do not add a generic shell tool.
