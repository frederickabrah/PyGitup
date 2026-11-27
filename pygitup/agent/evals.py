"""Ten read-only, verifiable evals for the agent-facing surface.

All evals are deterministic and offline; they exercise the same code paths the
MCP tools and `--json` CLI use, with mocked GitHub responses.
"""

import json
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List
from unittest.mock import Mock, patch


def _response(status=200, data=None):
    response = Mock()
    response.status_code = status
    response.json.return_value = data
    return response


def _record(eval_id, question, expected, actual):
    return {
        "id": eval_id,
        "question": question,
        "expected": expected,
        "actual": actual,
        "passed": expected == actual,
    }


def check_repo_info():
    from . import json_api

    payload = {"full_name": "octocat/Hello-World", "description": "fixture", "private": False}
    with patch.object(json_api, "_credentials", return_value=("octocat", "token", {})), \
         patch("pygitup.github.api.get_repo_info", return_value=_response(data=payload)):
        result = json_api.repo_info("octocat", "Hello-World")
    return _record(1, "What is the full name of the configured repository?",
                   "octocat/Hello-World", result.get("repo", {}).get("full_name"))


def check_issue_list():
    from . import json_api

    issues = [{"number": 1, "title": "a"}, {"number": 2, "title": "b"}]
    with patch.object(json_api, "_credentials", return_value=("u", "t", {})), \
         patch("pygitup.github.api.get_issues", return_value=_response(data=issues)):
        result = json_api.list_issues("u", "r", limit=1)
    return _record(2, "How many issues are on page one with limit 1?", 1, result.get("count"))


def check_pr_list():
    from . import json_api

    prs = [{"number": 7, "title": "fix", "state": "open"}]
    with patch.object(json_api, "_credentials", return_value=("u", "t", {})), \
         patch("pygitup.github.api.get_pull_requests", return_value=_response(data=prs)):
        result = json_api.list_pull_requests("u", "r")
    return _record(3, "What is the first pull request number?", 7,
                   result.get("items", [{}])[0].get("number"))


def check_latest_release():
    from . import json_api

    release = {"tag_name": "v2.4.7", "name": "Security"}
    with patch.object(json_api, "_credentials", return_value=("u", "t", {})), \
         patch("pygitup.github.api.get_latest_release", return_value=_response(data=release)):
        result = json_api.latest_release("u", "r")
    return _record(4, "What is the latest release tag?", "v2.4.7",
                   result.get("release", {}).get("tag_name"))


def check_token_status():
    from . import json_api

    health = {"status": "valid", "token_type": "personal_classic", "needs_rotation": False}
    with patch.object(json_api, "_credentials", return_value=("u", "t", {})), \
         patch("pygitup.utils.token_manager.check_token_health", return_value=health):
        result = json_api.token_status()
    return _record(5, "What is the token health status?", "valid",
                   result.get("health", {}).get("status"))


def check_offline_status():
    from . import json_api

    with tempfile.TemporaryDirectory() as directory:
        queue_path = Path(directory) / "queue.json"
        queue_path.write_text(json.dumps([
            {"status": "queued", "file": "a.py", "message": "m1"},
            {"status": "done", "file": "b.py", "message": "m2"},
        ]), encoding="utf-8")
        config = {"scheduling": {"offline_queue_file": str(queue_path)}}
        with patch.object(json_api, "_credentials", return_value=("u", "t", config)):
            result = json_api.offline_status()
    return _record(6, "How many commits are queued offline?", 1, result.get("queued_count"))


def check_security_scan():
    from . import json_api

    with tempfile.TemporaryDirectory() as directory:
        secret = "ghp_" + "E" * 36
        (Path(directory) / ".env").write_text(f"GITHUB_TOKEN={secret}\n", encoding="utf-8")
        result = json_api.security_scan(directory)
    return _record(7, "Does the scanner detect a credential in .env?", True,
                   result.get("findings_count", 0) >= 1)


def check_sbom_formats():
    from . import json_api

    result = json_api.sbom_formats()
    ids = [item.get("id") for item in result.get("formats", [])]
    return _record(8, "Which SBOM formats are supported?", ["spdx", "cyclonedx"], ids)


def check_version_info():
    from . import json_api

    result = json_api.version_info()
    comparator = result.get("comparator", {})
    return _record(9, "Is 2.4.7 newer than 2.4.6?", True, comparator.get("2.4.7 > 2.4.6"))


def check_tool_specs():
    from .mcp_server import TOOL_SPECS

    names = [spec["name"] for spec in TOOL_SPECS]
    read_only = sum(1 for spec in TOOL_SPECS if spec["annotations"]["readOnlyHint"])
    expected = [name.startswith("pygitup_") for name in names]
    passed = len(names) == 16 and all(expected) and read_only == 15
    return _record(10, "Are there 16 prefixed tools with 15 read-only and 1 write tool?", True, passed)


CHECKS: List[Callable[[], Dict[str, Any]]] = [
    check_repo_info,
    check_issue_list,
    check_pr_list,
    check_latest_release,
    check_token_status,
    check_offline_status,
    check_security_scan,
    check_sbom_formats,
    check_version_info,
    check_tool_specs,
]


def run_evals() -> Dict[str, Any]:
    """Run all evals and return a stable summary."""
    results = []
    for check in CHECKS:
        try:
            results.append(check())
        except Exception as exc:
            results.append({
                "id": len(results) + 1,
                "question": check.__doc__ or check.__name__,
                "expected": "no exception",
                "actual": f"{type(exc).__name__}: {exc}",
                "passed": False,
            })
    return {
        "ok": all(item["passed"] for item in results),
        "total": len(results),
        "passed": sum(1 for item in results if item["passed"]),
        "results": results,
    }
