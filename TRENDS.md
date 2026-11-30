# TRENDS — PyGitUp

_Last scan: 2026-11-30 · window: last 30 days (2026-10-31 → 2026-11-30) · scanner: software-trend-scout · previous scan: 2026-11-27_

## Target snapshot
- **What it is / does:** CLI + TUI command center with 40+ features across Git operations, GitHub API automation, security/compliance scanning (SAST, secrets, pip-audit, SBOM), AI-assisted commits/issues/releases/workflows, an internal autonomous agent, and an agent-facing JSON/MCP surface.
- **Category:** GitHub automation / developer security tooling / agent-assisted CLI.
- **Users:** solo developers, DevOps engineers, security teams, open-source maintainers (inferred from README use-case sections).
- **Current agent-readiness (0–5):** **5/5**. Present: `AGENTS.md`, `llms.txt`, `--json` for 10 read-only modes, stable exit codes, a 16-tool optional MCP server, a 10-check eval harness, a packaged agent skill (`pygitup.skill`), and CI. No documented gap remains.
- **Biggest AI-overlap risk:** Copilot CLI/App, `gh-aw`, GitHub MCP server, `gh --json`, and `gh event listen` now cover most generic issue/PR/release automation. PyGitUp's defensible surface is local encrypted credentials, offline queue, fail-closed scanning, and agent-callable safety.

## Competitive set
- **GitHub-native:** Copilot CLI / Copilot app / Copilot Automations / Agent Merge / Copilot Evals / secret scanning on demand; GitHub MCP server and GitHub-verified MCP connectors; `gh event listen`.
- **GitHub agentic tooling:** `github/gh-aw` (agentic workflows, safe outputs, declarative connectors), `gh-aw-mcpg`, official `gh` CLI with `--json` and `gh skill`.
- **Adjacent:** CLI/agent skill ecosystems (MCP servers, `AGENTS.md`, `llms.txt`, packaged skills), Dependabot/Renovate-style automation, GitHub Actions-native CI helpers.

## Trends (sourced; measured vs inferred)
| # | Trend | Source (date) | Measured/Inferred | Implication |
|---|-------|---------------|-------------------|-------------|
| 1 | Fail-closed agent safety is a release requirement: `gh-aw` v1.4.0 adds fail-closed safe-output authorization, token-broker auth, checksum-pinned downloads, and disables MCP write tools by default. | [gh-aw releases](https://github.com/github/gh-aw/releases) (2026-11-23) | **Measured** | PyGitUp's 15 read-only / 1 gated-write tool split is aligned. Keep write tools opt-in. |
| 2 | Event-driven agents replace polling: GitHub Event Streams and `gh event listen` let agents wait for PR reviews, state changes, and check-suite events with structured JSON output and no public webhook endpoint. | [Event Streams](https://github.blog/changelog/2026-11-17-github-event-streams-is-now-in-preview) (2026-11-17); [gh event listen](https://github.blog/changelog/2026-11-18-wait-for-pull-request-events-with-github-cli) (2026-11-18) | **Measured** | This is the in-window successor to the older Copilot Automations trigger story. An event-wait tool is plausible, but `gh` already owns it; differentiation remains low. |
| 3 | MCP connectors are distributed by GitHub as one-click services; 8 more services added in November, joining 25+ existing. | [GitHub Changelog](https://github.blog/changelog/2026-11-18-connect-supabase-box-calendly-and-more-to-copilot/) (2026-11-18) | **Measured** | MCP is a distribution channel; PyGitUp's MCP surface is now table stakes, not a novelty. |
| 4 | Agent customization has evaluation tooling: Copilot Evals public preview for skills, agents, and MCP tools. | [GitHub Changelog](https://github.blog/changelog/2026-11-17-github-copilot-evals-is-now-in-public-preview/) (2026-11-17) | **Measured** | PyGitUp's 10-check eval harness is the correct shape; expand only when new tools ship. |
| 5 | MCP vs CLI/skill cost is quantified: default MCP used ~42× the CLI's input tokens on Sonnet 5.5; capped results reduce but do not erase the gap. | [OpenRouter](https://openrouter.ai/blog/insights/mcp-vs-cli-vs-skills/) (2026-11-11) | **Measured** | Keeping narrow typed MCP tools plus `--json` CLI recipes is the correct hedge. Do not broaden the MCP catalog reflexively. |
| 6 | Secret scanning moves into agent workflows: on-demand secret scanning for developers and agents, with 500+ provider patterns and a fine-tuned model for non-format credentials; GitHub also reduced Slack false positives. | [Secret scanning on demand](https://github.blog/changelog/2026-11-17-secret-scanning-on-demand-for-developers-and-agents) (2026-11-17); [Slack false-positive reduction](https://github.blog/changelog/2026/11) (2026-11-23) | **Measured** | Validates PyGitUp's `pygitup_security_scan` MCP tool and local redaction boundary. Gap is GitHub-side history/repo scanning; PyGitUp stays local and fail-closed. |
| 7 | Agent skills became a first-class GitHub CLI object (`gh skill`) with install/search/publish and provenance pinning. | [GitHub Changelog](https://github.blog/changelog/2026-04-16-manage-agent-skills-with-github-cli/) (2026-04-16, older context; outside window) | **Measured** | `pygitup.skill` makes the CLI discoverable; provenance pinning is a future packaging improvement, not a missing capability. |

## AI / agent shifts
- **Measured:** GitHub is shipping agent autonomy into the platform (Event Streams, `gh event listen`, Agent Merge, MCP connectors, Evals, on-demand secret scanning).
- **Inferred:** Generic "run git/gh commands" wrappers are collapsing into the platform. PyGitUp's durable value is a security/safety layer with encrypted local state and an agent-callable control plane.
- **Measured:** `gh-aw` write tools are disabled by default and safety failures fail closed; PyGitUp matches this with one gated write tool.

## What changed since last scan
- **Window shifted:** 2026-10-28 → 2026-10-31. The Oct 28 Copilot Automations and connector-launch items are now **outside** the 30-day window and are treated as older context instead of current evidence.
- **New in-window signal:** GitHub Event Streams (Nov 17) and `gh event listen` (Nov 18). Replaces polling; reinforces the deliberate rejection of a PyGitUp trigger bridge.
- **New in-window signal:** on-demand secret scanning for developers and agents (Nov 17) plus Slack false-positive reduction (Nov 23). Validates the existing `pygitup_security_scan` MCP tool.
- **No new `gh-aw` release after v1.4.0 (Nov 23)** was found in the Nov 24–30 window. Do not claim one.
- **PyGitUp state changed:** version bumped to 2.5.0, banner rotation cleaned, agent surface completed, 25 commits still unpushed. Agent-readiness remains **5/5**.

## Sources
- [github/gh-aw releases](https://github.com/github/gh-aw/releases) — 2026-11-23
- [gh-aw weekly update 2026-11-16](https://github.github.com/gh-aw/blog/2026-11-16-weekly-update/) — 2026-11-16
- [GitHub Event Streams is now in preview](https://github.blog/changelog/2026-11-17-github-event-streams-is-now-in-preview) — 2026-11-17
- [Wait for pull request events with GitHub CLI](https://github.blog/changelog/2026-11-18-wait-for-pull-request-events-with-github-cli) — 2026-11-18
- [Secret scanning on demand for developers and agents](https://github.blog/changelog/2026-11-17-secret-scanning-on-demand-for-developers-and-agents) — 2026-11-17
- [Connect Supabase, Box, Calendly, and more to Copilot](https://github.blog/changelog/2026-11-18-connect-supabase-box-calendly-and-more-to-copilot/) — 2026-11-18
- [GitHub Copilot Evals public preview](https://github.blog/changelog/2026-11-17-github-copilot-evals-is-now-in-public-preview/) — 2026-11-17
- [MCP vs CLI vs Skills: What Each Costs in Context](https://openrouter.ai/blog/insights/mcp-vs-cli-vs-skills/) — 2026-11-11
- [November 2026 changelog archive](https://github.blog/changelog/2026/11) — accessed 2026-11-30
- [Manage agent skills with GitHub CLI](https://github.blog/changelog/2026-04-16-manage-agent-skills-with-github-cli/) — 2026-04-16 (older context)

<!-- Keep this file current. Diff against .trends/<previous-date>/ on each run. -->
