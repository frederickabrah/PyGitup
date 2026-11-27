# PyGitUp agent command reference

## Read-only MCP tools (enabled by default)

| Tool | Required args | Optional args |
|------|---------------|---------------|
| `pygitup_repo_info` | owner, repo | — |
| `pygitup_issue_list` | owner, repo | state, limit, offset |
| `pygitup_pr_list` | owner, repo | state, limit, offset |
| `pygitup_release_latest` | owner, repo | — |
| `pygitup_security_scan` | — | directory, include_deps |
| `pygitup_token_status` | — | — |
| `pygitup_offline_status` | — | — |
| `pygitup_repo_health` | owner, repo | — |
| `pygitup_fork_intel` | owner, repo | — |
| `pygitup_commit_history` | owner, repo | limit |
| `pygitup_repo_languages` | owner, repo | — |
| `pygitup_security_alerts` | owner, repo | — |
| `pygitup_workflow_list` | owner, repo | limit |
| `pygitup_gist_list` | — | limit |
| `pygitup_bulk_repos` | — | limit |

## Write tool (disabled unless `PYGITUP_MCP_ALLOW_WRITE=1`)

`pygitup_pr_create`: owner, repo, title, head; optional base, body, dry_run (default true), confirmation.

Real write example:

```json
{
  "owner": "octocat",
  "repo": "Hello-World",
  "title": "fix: typo",
  "head": "fix-typo",
  "dry_run": false,
  "confirmation": "CREATE PR octocat/Hello-World"
}
```

## JSON CLI examples

```bash
pygitup --json --mode repo-info --url https://github.com/octocat/Hello-World
pygitup --json --mode fork-intel --url https://github.com/octocat/Hello-World
pygitup --json --mode analytics --url https://github.com/octocat/Hello-World
pygitup --json --mode audit --url https://github.com/octocat/Hello-World
pygitup --json --mode bulk-mgmt --limit 10
pygitup --json --mode supply-chain
pygitup --json --mode offline-queue
pygitup --mode agent-eval
```

All JSON responses use the envelope `{"ok": bool, ...}` plus capability-specific fields. List tools include `total_count`, `count`, `offset`, `has_more`, and `next_offset`.
