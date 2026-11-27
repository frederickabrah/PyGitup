# PyGitUp v2.5.0 — Agent Control Plane

## Highlights

- **Structured JSON API** for 10 read-only modes with color-free stdout and stable exit codes (`0/1/2/3/4/5`).
- **Optional MCP server** with 16 typed tools: 15 read-only and 1 write (`pr_create`) disabled by default.
- Write operations require dry-run by default and typed confirmation (`CREATE PR owner/repo`).
- **Agent eval harness**: `pygitup --mode agent-eval` runs 10 deterministic offline checks.
- **Agent discovery files**: `AGENTS.md`, `llms.txt`, packaged skill `pygitup.skill`.
- **CI matrix** on Python 3.9–3.13 running compile, ruff, pytest, and evals.
- All tool results pass through the shared `sanitize_for_ai()` redaction boundary.

## Security remediation included since v2.4.7

- Removed token-in-URL push paths; all authenticated Git operations use `GIT_ASKPASS`.
- Rebuilt encrypted profile wizard with atomic writes, salt reuse, and password verification.
- Fixed scanner fail-open behavior and secret exfiltration; scanner now covers `.env`/dotfiles and fails closed.
- Hardened agent tools: read-only allowlist, confirmation for destructive tools, minimal subprocess environment.
- Fixed credential leak, hook/parser mismatch, AI key routing, token tracking, repo-name validation, and infinite retry loop.

## Install

```bash
pip install -r requirements.txt
pip install -e .
pip install pygitup[mcp]   # optional MCP support
```

## Quick verification

```bash
python -m pytest -q
pygitup --mode agent-eval
```

**Full changelog:** `git log v2.4.7..v2.5.0`
