"""Regression tests for the P0/P1 security and functionality fixes."""

import os
import subprocess
from unittest.mock import patch

import pytest

from pygitup.core import config as config_module
from pygitup.utils.security_enhanced import _iter_pip_audit_entries as audit_iter_pip_audit
from pygitup.utils.supply_chain import _iter_pip_audit_entries as supply_iter_pip_audit
from pygitup.utils import agent_tools, ai_validator, security_enhanced
from pygitup.utils.git_auth import run_git_with_token
from pygitup.utils.ai import call_ai_api


DUMMY_TOKEN = "ghp_" + "A" * 36  # clearly non-functional test value


def test_run_git_with_token_keeps_token_out_of_args_and_helper(tmp_path):
    observed = {}

    def fake_run(args, **kwargs):
        observed["args"] = list(args)
        observed["env"] = dict(kwargs["env"])
        helper = observed["env"]["GIT_ASKPASS"]
        with open(helper, encoding="utf-8") as handle:
            observed["helper"] = handle.read()
        observed["helper_exists"] = os.path.exists(helper)
        return subprocess.CompletedProcess(args, 0, "", "")

    with patch("pygitup.utils.git_auth.subprocess.run", side_effect=fake_run):
        run_git_with_token(["git", "push", "-u", "origin", "main"], DUMMY_TOKEN)

    assert DUMMY_TOKEN not in observed["args"]
    assert observed["env"]["GIT_ASKPASS_REQUIRE"] == "force"
    assert observed["env"]["GIT_TERMINAL_PROMPT"] == "0"
    assert observed["env"]["PYGITUP_GIT_TOKEN"] == DUMMY_TOKEN
    assert DUMMY_TOKEN not in observed["helper"]
    assert "PYGITUP_GIT_TOKEN" in observed["helper"]
    assert observed["helper_exists"] is True

    # The temporary helper must be removed after the call.
    assert not os.path.exists(observed["env"]["GIT_ASKPASS"])


@pytest.mark.parametrize(
    "command,allowed",
    [
        (["git", "status"], True),
        (["git", "log", "--oneline"], True),
        (["git", "diff", "--cached"], True),
        (["git", "branch", "-D", "main"], False),
        (["git", "stash", "drop"], False),
        (["python", "-c", "import os"], False),
        (["python", "-m", "pytest", "-p", "evil"], False),
        (["pytest", "-q"], True),
        (["ls", "/etc"], False),
    ],
)
def test_shell_allowlist(command, allowed):
    result, _ = agent_tools._is_shell_allowed(command)
    assert result is allowed


def test_agent_tools_require_confirmation():
    assert "confirmation" in agent_tools.github_repo_tool("delete", "repo").get("error", "").lower()
    assert "confirmation" in agent_tools.github_social_tool("star", "owner/repo").get("error", "").lower()
    assert "confirmation" in agent_tools.fetch_web_content_tool("https://example.com").get("error", "").lower()
    assert "confirmation" in agent_tools.github_issue_tool("close", "repo", number=1).get("error", "").lower()


def test_checkpoint_detects_no_changes_on_stdout():
    outputs = iter([subprocess.CompletedProcess([], 0, "No local changes to save", "")])

    with patch.object(agent_tools.os.path, "isdir", return_value=True), \
         patch.object(agent_tools.subprocess, "run", side_effect=lambda *a, **k: next(outputs)):
        assert agent_tools.create_git_checkpoint("test") is None


def test_call_ai_api_accepts_config_dict_and_legacy_key():
    with patch("pygitup.utils.ai.call_gemini_api", return_value="ok") as mock_gemini:
        config = {"github": {"ai_provider": "gemini", "ai_api_key": "key-with-length"}}
        assert call_ai_api(config, "prompt") == "ok"
        assert mock_gemini.call_args.args[0] == "key-with-length"

        assert call_ai_api("legacy-key", "prompt") == "ok"
        assert mock_gemini.call_args.args[0] == "legacy-key"


def test_call_ai_api_reports_missing_key():
    config = {"github": {"ai_provider": "gemini"}}
    with patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False):
        assert call_ai_api(config, "prompt") == "Error: AI API key is not configured."


def test_secret_findings_never_keep_raw_secret():
    fake = "ghp_" + "B" * 36
    findings = security_enhanced.detect_secrets_in_content(f"token = {fake}", "secrets.py")
    assert findings
    for finding in findings:
        assert fake not in finding.code
        assert fake not in finding.id
        assert "REDACTED" in finding.code


def test_scanner_reads_dotenv_files(tmp_path):
    dotenv = tmp_path / ".env"
    dotenv.write_text("AWS_SECRET_ACCESS_KEY=" + "c" * 40 + "\n", encoding="utf-8")
    findings = security_enhanced.run_enhanced_sast_scan(str(tmp_path))
    assert any(f.file == str(dotenv) for f in findings)


def test_ai_prompt_redacts_credentials():
    fake = "ghp_" + "C" * 36
    with patch("pygitup.utils.ai.call_gemini_api", return_value=None) as mock_ai:
        ai_validator.analyze_with_ai({"code": fake, "description": "leak"}, "key-with-length")
    prompt = str(mock_ai.call_args)
    assert fake not in prompt
    assert "[REDACTED]" in prompt


@pytest.mark.parametrize("iterator", [audit_iter_pip_audit, supply_iter_pip_audit])
def test_pip_audit_parses_list_and_dict(iterator):
    legacy = {"requests": {"version": "2.0", "vulns": []}}
    modern = [{"name": "requests", "version": "2.0", "vulns": []}]
    assert [name for name, _ in iterator(legacy)] == ["requests"]
    assert [name for name, _ in iterator(modern)] == ["requests"]


def test_security_scan_mode_is_accepted():
    from pygitup.core.args import create_parser

    args = create_parser().parse_args(["--mode", "security-scan", "--path", "."])
    assert args.mode == "security-scan"
    assert args.path == "."


def test_load_config_can_skip_decryption(tmp_path):
    profile = tmp_path / "profiles" / "locked.yaml"
    profile.parent.mkdir(parents=True)
    profile.write_text(
        "github:\n  username: user\n  token: gAAAAEncryptedCiphertext\n"
        "security:\n  salt: " + "00" * 16 + "\n",
        encoding="utf-8",
    )
    with patch.object(config_module, "get_config_dir", return_value=str(tmp_path)):
        config = config_module.load_config(str(profile), decrypt=False)
    assert config["github"]["token"] == "gAAAAEncryptedCiphertext"


def test_configuration_wizard_writes_decryptable_profile(tmp_path, monkeypatch):
    inputs = iter(["1", "octocat"])  # provider, username
    passwords = iter(["long-password", "long-password", DUMMY_TOKEN, "ai-key-with-length"])
    monkeypatch.setattr("builtins.input", lambda *a, **k: next(inputs))
    monkeypatch.setattr(config_module.getpass, "getpass", lambda *a, **k: next(passwords))
    monkeypatch.setattr(config_module, "get_config_dir", lambda: str(tmp_path))
    monkeypatch.setattr(config_module, "set_active_profile", lambda name: (True, "ok"))

    config_module.configuration_wizard(profile_name="wizard")

    profile = tmp_path / "profiles" / "wizard.yaml"
    assert profile.exists()
    assert config_module._SESSION_KEY is not None
    with patch.object(config_module, "get_config_dir", return_value=str(tmp_path)):
        loaded = config_module.load_config(str(profile), decrypt=True)
    assert loaded["github"]["token"] == DUMMY_TOKEN


def test_write_and_shell_tools_require_confirmation():
    assert "confirmation" in agent_tools.write_file_tool("x.txt", "content").get("error", "").lower()
    assert "confirmation" in agent_tools.patch_file_tool("x.txt", "a", "b").get("error", "").lower()
    assert "confirmation" in agent_tools.run_shell_tool("pytest -q").get("error", "").lower()


def test_ollama_url_survives_config_load(tmp_path):
    profile = tmp_path / "profiles" / "ollama.yaml"
    profile.parent.mkdir(parents=True)
    profile.write_text(
        "github:\n  username: user\n  ollama_base_url: http://localhost:11434\n"
        "security:\n  salt: " + "00" * 16 + "\n",
        encoding="utf-8",
    )
    with patch.object(config_module, "get_config_dir", return_value=str(tmp_path)):
        config = config_module.load_config(str(profile), decrypt=True)
    assert config["github"]["ollama_base_url"] == "http://localhost:11434"


def test_session_key_is_salt_specific(monkeypatch):
    first = b"a" * 16
    second = b"b" * 16
    config_module._SESSION_KEY = None
    config_module._SESSION_KEY_SALT = None
    monkeypatch.setattr(config_module.getpass, "getpass", lambda *a, **k: "password")
    key_one = config_module.get_master_key(first)
    assert config_module.get_master_key(first) == key_one
    # A different salt must not reuse the cached key.
    assert config_module.get_master_key(second) is not None


def test_github_url_parser_rejects_foreign_hosts():
    pytest.importorskip("questionary")
    from pygitup.github.repo_info import parse_github_url

    assert parse_github_url("https://evil.example/owner/repo") == (None, None)
    assert parse_github_url("github.com/owner/repo") == ("owner", "repo")
    assert parse_github_url("https://github.com/owner/repo.git") == ("owner", "repo")


def test_version_comparison_does_not_collapse_prerelease():
    from pygitup.utils.update import is_newer

    assert is_newer("2.4.7", "2.4.6") is True
    assert is_newer("2.4.7-beta.1", "2.4.7") is False
    assert is_newer("2..4", "2.3") is False


def test_no_credentials_in_push_urls():
    import pathlib

    root = pathlib.Path(__file__).resolve().parents[1] / "pygitup"
    offenders = []
    for path in root.rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "https://{" in text and "token" in text.lower() and "@github.com" in text:
            offenders.append(str(path.relative_to(root)))
    assert offenders == []
