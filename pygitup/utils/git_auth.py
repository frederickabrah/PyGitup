"""Authenticated Git helpers that never expose tokens in argv or config.

A personal access token passed as ``https://TOKEN@github.com/...`` leaks into
process listings and, with ``git push -u``, into ``.git/config``. These helpers
instead use ``GIT_ASKPASS`` with the token supplied through the environment.
The helper script on disk contains no secret and is removed immediately.
"""

import os
import stat
import subprocess
import tempfile


_ASKPASS_SCRIPT = """#!/bin/sh
case "$1" in
  *sername*|*Sername*) printf '%s\\n' "${PYGITUP_GIT_USERNAME:-x-access-token}" ;;
  *) printf '%s\\n' "$PYGITUP_GIT_TOKEN" ;;
esac
"""


def run_git_with_token(args_list, token, timeout=None, check=True):
    """Run Git with a token supplied through GIT_ASKPASS.

    Args:
        args_list: Git command as a list, e.g. ``["git", "push", "-u", "origin", "main"]``.
        token: GitHub personal access token.
        timeout: Optional subprocess timeout in seconds.
        check: Raise ``CalledProcessError`` on a non-zero exit status.

    Returns:
        ``subprocess.CompletedProcess``.

    Raises:
        ValueError: If no token is supplied.
    """
    if not token:
        raise ValueError("An authentication token is required for this Git operation.")

    fd, helper_path = tempfile.mkstemp(prefix="pygitup-askpass-", suffix=".sh")
    try:
        with os.fdopen(fd, "w") as helper:
            helper.write(_ASKPASS_SCRIPT)
        os.chmod(helper_path, stat.S_IRUSR | stat.S_IWUSR | stat.S_IXUSR)

        env = os.environ.copy()
        env["GIT_ASKPASS"] = helper_path
        env["GIT_ASKPASS_REQUIRE"] = "force"
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["PYGITUP_GIT_TOKEN"] = token
        env.setdefault("PYGITUP_GIT_USERNAME", "x-access-token")

        return subprocess.run(
            args_list,
            check=check,
            capture_output=True,
            text=True,
            env=env,
            timeout=timeout,
        )
    finally:
        try:
            os.unlink(helper_path)
        except OSError:
            pass


def set_clean_remote(remote_url, remote_name="origin"):
    """Point a Git remote at a credential-free URL."""
    listing = subprocess.run(["git", "remote"], capture_output=True, text=True)
    if remote_name in listing.stdout.splitlines():
        subprocess.run(
            ["git", "remote", "set-url", remote_name, remote_url],
            check=True,
            capture_output=True,
            text=True,
        )
    else:
        subprocess.run(
            ["git", "remote", "add", remote_name, remote_url],
            check=True,
            capture_output=True,
            text=True,
        )
