# TRENDS — PyGitUp

_Last scan: 2026-11-27 · window: last 30 days (2026-10-28 → 2026-11-27) · scanner: software-trend-scout_

## Target snapshot
- **What it is / does:** CLI + TUI command center with 40+ features across Git operations, GitHub API automation, security/compliance scanning (SAST, secrets, pip-audit, SBOM), AI-assisted commits/issues/releases/workflows, and an internal autonomous agent.
- **Category:** GitHub automation / developer security tooling / agent-assisted CLI.
- **Users:** solo developers, DevOps engineers, security teams, open-source maintainers (inferred from README use-case sections).
- **Current agent-readiness (0–5):** **1/5**. There is an internal Gemini tool-calling agent (`AGENT_TOOLS_SPEC`), but no external MCP server, no `--json` output, no stable documented exit codes, no `AGENTS.md`, no `llms.txt`, no packaged agent skill, and no CI (measured from `.trends/repo-facts.json`).
- **Biggest AI-overlap risk:** Copilot CLI/App, GitHub Agentic Workflows (`gh-aw`), GitHub MCP server, and `gh --json` now perform most issue/PR/release/CI automation natively. PyGitUp's convenience wrappers are commoditized; its defensible surface is local encrypted credentials, offline queue, deep security scanning, and agent-callable safety.

## Competitive set
- **GitHub-native:** Copilot CLI / Copilot app / Copilot Automations / Agent Merge / Copilot Evals; GitHub MCP server and GitHub-verified MCP connectors.
- **GitHub agentic tooling:** `github/gh-aw` (agentic workflows, safe outputs, declarative connectors), `gh-aw-mcpg`, official `gh` CLI with `--json` and `gh skill`.
- **Adjacent:** CLI/agent skill ecosystems (MCP servers, `AGENTS.md`, `llms.txt`, packaged skills), Dependabot/Renovate-style automation, GitHub Actions-native CI helpers.

## Trends (sourced; measured vs inferred)
| # | Trend | Source (date) | Measured/Inferred | Implication |
|---|-------|---------------|-------------------|-------------|
| 1 | Fail-closed agent safety becomes a release requirement: `gh-aw` v1.4.0 adds fail-closed safe-output authorization, token-broker auth, checksum-pinned downloads, and disables MCP write tools by default; v1.3.1 requires checksum pins and rejects unenforced MCP access controls. | [gh-aw releases](https://github.com/github/gh-aw/releases) (2026-11-23, 2026-11-18) | **Measured** | PyGitUp's confirmation, allowlists, and credential handling are now table stakes; it should advertise and structure them as explicit read/write tool tiers, not implicit UI prompts. |
| 2 | Copilot Automations gains external REST triggers, 24 new GitHub event triggers, chaining, custom MCP tools, and per-run/day/week/month AI credit limits. | [GitHub Changelog](https://github.blog/changelog/2026-10-28-new-tools-triggers-and-cost-controls-for-copilot-automations/) (2026-10-28) | **Measured** | A "workflow trigger + budget guard" layer is relevant; PyGitUp can expose its security scan and repo operations as triggerable, metered automation steps. |
| 3 | MCP connectors are being distributed by GitHub as one-click services; 8 more services added in November, joining 25+ existing. | [GitHub Changelog](https://github.blog/changelog/2026-11-18-connect-supabase-box-calendly-and-more-to-copilot/) (2026-11-18) | **Measured** | MCP is a distribution channel, not a niche protocol. PyGitUp without an MCP surface is invisible to these agent users. |
| 4 | Agent customization now has evaluation tooling: Copilot Evals public preview for skills, agents, and MCP tools. | [GitHub Changelog](https://github.blog/changelog/2026-11-17-github-copilot-evals-is-now-in-public-preview/) (2026-11-17) | **Measured** | An eval suite is becoming necessary proof that agent tools behave safely and correctly; add 10 read-only verifiable checks before shipping an MCP surface. |
| 5 | MCP vs CLI/skill trade-off is quantified: OpenRouter's benchmark found default MCP used ~42× the CLI's input tokens on Sonnet 5.5; capped tool results reduced that but not to CLI levels. Arize found CLI/skills compose better on open-ended analysis while MCP wins on typed write endpoints. | [OpenRouter](https://openrouter.ai/blog/insights/mcp-vs-cli-vs-skills/) (2026-11-11); [Arize](https://arize.com/blog/mcp-vs-cli-skills-for-agents-what-our-eval-found-and-which-you-should-use/) (2026-05-01, outside window but corroborating) | **Measured** (cost figures) + **inferred** (fit for PyGitUp) | Ship both: narrow typed MCP tools for safe writes plus `--json`/skill CLI recipes for composed analysis. Do not expose 40 broad MCP tools. |
| 6 | Agent skills became a first-class GitHub CLI object (`gh skill`) with install/search/publish and provenance pinning. | [GitHub Changelog](https://github.blog/changelog/2026-04-16-manage-agent-skills-with-github-cli/) (2026-04-16, older context; not in 30-day window) | **Measured** | `AGENTS.md` + `llms.txt` + a packaged skill make PyGitUp discoverable; without them an agent must guess the CLI. |

## AI / agent shifts
- **Measured:** GitHub is shipping agent autonomy into the platform (Agent Merge, scheduled automations, external triggers, custom MCP tools, cost controls, evals).
- **Inferred:** The value of a standalone "run git/gh commands" wrapper is collapsing. PyGitUp's remaining durable value is (a) a security/safety layer with encrypted local credentials and offline queue, (b) deep local scanning, and (c) becoming the agent-facing control plane for those capabilities.
- **Measured:** `gh-aw` write tools are disabled by default and require explicit opt-in; safety failures fail closed. This confirms least-privilege defaults are now expected.

## What changed since last scan
- No prior `.trends/` snapshot exists; this is the baseline scan.

## Sources
- [github/gh-aw releases](https://github.com/github/gh-aw/releases) — 2026-11-23, 2026-11-18, 2026-11-13
- [gh-aw weekly update 2026-11-16](https://github.github.com/gh-aw/blog/2026-11-16-weekly-update/)
- [New tools, triggers, and cost controls for Copilot Automations](https://github.blog/changelog/2026-10-28-new-tools-triggers-and-cost-controls-for-copilot-automations/) — 2026-10-28
- [Connect Supabase, Box, Calendly, and more to Copilot](https://github.blog/changelog/2026-11-18-connect-supabase-box-calendly-and-more-to-copilot/) — 2026-11-18
- [GitHub Copilot Evals public preview](https://github.blog/changelog/2026-11-17-github-copilot-evals-is-now-in-public-preview/) — 2026-11-17
- [MCP vs CLI vs Skills: What Each Costs in Context](https://openrouter.ai/blog/insights/mcp-vs-cli-vs-skills/) — 2026-11-11
- [MCP vs CLI Skills for Agents: What Our Eval Found](https://arize.com/blog/mcp-vs-cli-skills-for-agents-what-our-eval-found-and-which-you-should-use/) — 2026-05-01 (older context)
- [Manage agent skills with GitHub CLI](https://github.blog/changelog/2026-04-16-manage-agent-skills-with-github-cli/) — 2026-04-16 (older context)

<!-- Keep this file current. Diff against .trends/<previous-date>/ on each run. -->
