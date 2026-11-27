"""Optional MCP server exposing PyGitUp's read-only capabilities to agents.

The SDK is intentionally imported only inside build_server()/run_server() so
that installing PyGitUp does not require MCP. Write tools are disabled unless
PYGITUP_MCP_ALLOW_WRITE=1 is set explicitly.
"""

import json
import os
from typing import Any, Dict

from . import json_api


TOOL_SPECS = [
    {
        "name": "pygitup_repo_info",
        "description": "Get repository metadata from GitHub using the configured PyGitUp profile.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
        "write": False,
    },
    {
        "name": "pygitup_issue_list",
        "description": "List issues in a repository with offset pagination. Read-only.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
        "write": False,
    },
    {
        "name": "pygitup_pr_list",
        "description": "List pull requests in a repository with offset pagination. Read-only.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
        "write": False,
    },
    {
        "name": "pygitup_release_latest",
        "description": "Get the latest release for a repository. Read-only.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
        "write": False,
    },
    {
        "name": "pygitup_security_scan",
        "description": "Run the local fail-closed security scan on a directory. Read-only.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
        "write": False,
    },
    {
        "name": "pygitup_token_status",
        "description": "Report token health without exposing the token itself. Read-only.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
        "write": False,
    },
    {
        "name": "pygitup_offline_status",
        "description": "Summarize queued offline commits. Read-only.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
        "write": False,
    },
    {
        "name": "pygitup_pr_create",
        "description": "Create a pull request. Dry-run by default; requires typed confirmation for real writes.",
        "annotations": {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False, "openWorldHint": True},
        "write": True,
    },
]


def call_tool(name: str, **kwargs) -> Dict[str, Any]:
    """Call a named tool without requiring the MCP SDK (used by tests/CLI)."""
    if name == "pygitup_repo_info":
        return json_api.repo_info(kwargs["owner"], kwargs["repo"])
    if name == "pygitup_issue_list":
        return json_api.list_issues(
            kwargs["owner"], kwargs["repo"], kwargs.get("state", "open"),
            kwargs.get("limit", 20), kwargs.get("offset", 0),
        )
    if name == "pygitup_pr_list":
        return json_api.list_pull_requests(
            kwargs["owner"], kwargs["repo"], kwargs.get("state", "open"),
            kwargs.get("limit", 20), kwargs.get("offset", 0),
        )
    if name == "pygitup_release_latest":
        return json_api.latest_release(kwargs["owner"], kwargs["repo"])
    if name == "pygitup_security_scan":
        return json_api.security_scan(kwargs.get("directory", "."), kwargs.get("include_deps", False))
    if name == "pygitup_token_status":
        return json_api.token_status()
    if name == "pygitup_offline_status":
        return json_api.offline_status()
    if name == "pygitup_pr_create":
        return json_api.create_pull_request(
            kwargs["owner"], kwargs["repo"], kwargs["title"], kwargs["head"],
            kwargs.get("base", "main"), kwargs.get("body", ""),
            kwargs.get("dry_run", True), kwargs.get("confirmation", ""),
        )
    return {"ok": False, "error": f"Unknown tool: {name}"}


def build_server(allow_write=None):
    """Build and return a FastMCP server instance."""
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise ImportError(
            "MCP support requires the 'mcp' package. Install with: pip install mcp"
        ) from exc

    if allow_write is None:
        allow_write = os.environ.get("PYGITUP_MCP_ALLOW_WRITE") == "1"

    server = FastMCP("pygitup_mcp")

    def _register(spec, func):
        return server.tool(name=spec["name"], annotations=spec["annotations"])(func)

    def repo_info(owner: str, repo: str) -> str:
        """Get repository metadata. Credentials come from the active PyGitUp profile."""
        return json.dumps(call_tool("pygitup_repo_info", owner=owner, repo=repo), indent=2)

    def issue_list(owner: str, repo: str, state: str = "open", limit: int = 20, offset: int = 0) -> str:
        """List issues with offset pagination. Read-only."""
        return json.dumps(call_tool(
            "pygitup_issue_list", owner=owner, repo=repo, state=state, limit=limit, offset=offset
        ), indent=2)

    def pr_list(owner: str, repo: str, state: str = "open", limit: int = 20, offset: int = 0) -> str:
        """List pull requests with offset pagination. Read-only."""
        return json.dumps(call_tool(
            "pygitup_pr_list", owner=owner, repo=repo, state=state, limit=limit, offset=offset
        ), indent=2)

    def release_latest(owner: str, repo: str) -> str:
        """Get the latest release. Read-only."""
        return json.dumps(call_tool("pygitup_release_latest", owner=owner, repo=repo), indent=2)

    def security_scan(directory: str = ".", include_deps: bool = False) -> str:
        """Run a local, fail-closed security scan. Read-only."""
        return json.dumps(call_tool(
            "pygitup_security_scan", directory=directory, include_deps=include_deps
        ), indent=2)

    def token_status() -> str:
        """Report token health without exposing credentials. Read-only."""
        return json.dumps(call_tool("pygitup_token_status"), indent=2)

    def offline_status() -> str:
        """Summarize queued offline commits. Read-only."""
        return json.dumps(call_tool("pygitup_offline_status"), indent=2)

    by_name = {
        "pygitup_repo_info": repo_info,
        "pygitup_issue_list": issue_list,
        "pygitup_pr_list": pr_list,
        "pygitup_release_latest": release_latest,
        "pygitup_security_scan": security_scan,
        "pygitup_token_status": token_status,
        "pygitup_offline_status": offline_status,
    }

    for spec in TOOL_SPECS:
        if spec["write"] and not allow_write:
            continue
        if spec["write"]:
            def pr_create(
                owner: str, repo: str, title: str, head: str,
                base: str = "main", body: str = "", dry_run: bool = True,
                confirmation: str = "",
            ) -> str:
                """Create a PR. Dry-run by default; requires typed confirmation."""
                return json.dumps(call_tool(
                    "pygitup_pr_create", owner=owner, repo=repo, title=title,
                    head=head, base=base, body=body, dry_run=dry_run,
                    confirmation=confirmation,
                ), indent=2)
            _register(spec, pr_create)
        else:
            _register(spec, by_name[spec["name"]])

    return server


def run_server():
    """Run the MCP server over stdio."""
    build_server().run(transport="stdio")
