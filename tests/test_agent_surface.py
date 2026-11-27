import json
from unittest.mock import Mock, patch

from pygitup.agent import json_api
from pygitup.agent.evals import run_evals
from pygitup.agent.exit_codes import (
    EXIT_AUTH,
    EXIT_INTERNAL,
    EXIT_NETWORK,
    EXIT_OK,
    EXIT_POLICY,
    EXIT_USER_ERROR,
    exit_code_for_exception,
)
from pygitup.agent.mcp_server import TOOL_SPECS, call_tool
from pygitup.core.args import create_parser


def test_json_flag_and_new_modes_parse():
    parser = create_parser()
    args = parser.parse_args(["--mode", "repo-info", "--json", "--url", "https://github.com/u/r"])
    assert args.json is True
    assert args.mode == "repo-info"
    assert parser.parse_args(["--mode", "agent-eval"]).mode == "agent-eval"
    assert parser.parse_args(["--mode", "mcp-server"]).mode == "mcp-server"


def test_all_agent_evals_pass():
    result = run_evals()
    assert result["total"] == 10
    assert result["passed"] == 10, result["results"]
    assert result["ok"] is True


def test_json_emit_is_redacted_and_color_free(capsys):
    json_api.emit({"token": "ghp_" + "A" * 36, "nested": ["AIza" + "b" * 35]})
    output = capsys.readouterr().out
    assert "ghp_" not in output
    assert "AIza" not in output
    assert "[REDACTED]" in output
    json.loads(output)


def test_tool_specs_have_annotations_and_prefixes():
    assert len(TOOL_SPECS) == 16
    assert all(spec["name"].startswith("pygitup_") for spec in TOOL_SPECS)
    assert sum(1 for spec in TOOL_SPECS if spec["annotations"]["readOnlyHint"]) == 15
    assert sum(1 for spec in TOOL_SPECS if spec["write"]) == 1


def test_pr_create_refuses_real_write_without_confirmation():
    result = call_tool(
        "pygitup_pr_create", owner="u", repo="r", title="t", head="feature",
        dry_run=False, confirmation="",
    )
    assert result["ok"] is False
    assert result["policy"] is True
    assert "CREATE PR u/r" in result["error"]


def test_pr_create_dry_run_is_safe():
    result = call_tool(
        "pygitup_pr_create", owner="u", repo="r", title="t", head="feature",
    )
    assert result["ok"] is True
    assert result["dry_run"] is True
    assert result["preview"]["base"] == "main"


def test_call_tool_rejects_unknown_name():
    assert call_tool("pygitup_nope")["ok"] is False


def test_exit_code_mapping():
    assert exit_code_for_exception(PermissionError("x")) == EXIT_AUTH
    assert exit_code_for_exception(ValueError("x")) == EXIT_USER_ERROR
    assert exit_code_for_exception(TimeoutError("x")) == EXIT_NETWORK
    assert exit_code_for_exception(Exception("confirmation policy")) == EXIT_POLICY
    assert exit_code_for_exception(Exception("other")) == EXIT_INTERNAL


def test_repo_info_json_path_uses_configured_credentials():
    payload = {"full_name": "u/r", "description": "d"}
    response = Mock(status_code=200)
    response.json.return_value = payload
    with patch.object(json_api, "_credentials", return_value=("u", "token", {})), \
         patch("pygitup.github.api.get_repo_info", return_value=response):
        result = json_api.repo_info("u", "r")
    assert result["ok"] is True
    assert result["repo"]["full_name"] == "u/r"
    assert "token" not in json.dumps(result)
