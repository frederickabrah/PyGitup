
import requests
import subprocess
import os
import sys
import re
from .. import __version__
from .ui import print_info, print_success, print_error, print_warning

# CAUTION: Case-sensitive URL
GITHUB_RAW_VERSION_URL = "https://raw.githubusercontent.com/frederickabrah/PyGitUp/main/pygitup/__init__.py"

def _version_tuple(version):
    """Parse only the leading numeric release segments of a version."""
    parts = []
    for segment in str(version).split("."):
        match = re.match(r"^(\d+)(.*)$", segment)
        if not match:
            break
        parts.append(int(match.group(1)))
        if match.group(2):
            # Prerelease/build suffix: stop reporting later segments.
            break
    return tuple(parts)


def is_newer(latest, current):
    """Compare release versions without collapsing prerelease labels."""
    l_parts = _version_tuple(latest)
    c_parts = _version_tuple(current)
    if not l_parts or not c_parts:
        return False
    width = max(len(l_parts), len(c_parts))
    l_parts += (0,) * (width - len(l_parts))
    c_parts += (0,) * (width - len(c_parts))
    return l_parts > c_parts

def check_for_updates():
    """Checks GitHub for a newer version using robust Regex parsing."""
    try:
        response = requests.get(GITHUB_RAW_VERSION_URL, timeout=5, verify=True, allow_redirects=False)
        if response.status_code == 200:
            content = response.text
            # Regex to find __version__ = "X.Y.Z" regardless of spaces or comments
            match = re.search(r'^\s*__version__\s*=\s*["\']([^"\\]+)["\']', content, re.MULTILINE)
            if match:
                latest_version = match.group(1)
                
                if is_newer(latest_version, __version__):
                    print_warning(f"🚀 A new update is available: v{latest_version} (Current: v{__version__})")
                    if (
                        os.environ.get("PYGITUP_NON_INTERACTIVE") == "1"
                        or not getattr(sys.stdin, "isatty", lambda: False)()
                    ):
                        return
                    confirm = input("Would you like to auto-update now? (y/n): ").lower()
                    if confirm == 'y':
                        perform_update()
    except Exception as e:
        if os.environ.get("PYGITUP_DEBUG"):
            print_warning(f"Update check skipped: {e}")

def perform_update():
    """Executes a deep full-system update (hardened)."""
    print_warning("Update will fetch code and execute installer. Verify source before proceeding.")
    confirm2 = input("Type 'UPDATE' to confirm you trust https://github.com/frederickabrah/PyGitUp: ").strip()
    if confirm2 != "UPDATE":
        print_info("Update cancelled.")
        return
    print_info("Initiating update sequence...")

    try:
        # Determine package root more robustly
        import pygitup
        package_base = os.path.dirname(os.path.abspath(pygitup.__file__))
        package_root = os.path.dirname(package_base)

        # Check if we are in a git repository
        try:
            # Use git to find the real top-level directory
            root_check = subprocess.run(["git", "-C", package_root, "rev-parse", "--show-toplevel"],
                                      capture_output=True, text=True)
            if root_check.returncode == 0:
                candidate = root_check.stdout.strip()
                # Ensure candidate is inside expected package tree to avoid traversal
                if candidate and os.path.isdir(os.path.join(candidate, ".git")):
                    package_root = candidate
        except Exception:
            pass

        if os.path.exists(os.path.join(package_root, ".git")):
            print_info(f"Synchronizing source at: {package_root}")
            # Verify origin is the expected upstream before pulling (supply-chain guard)
            try:
                origin = subprocess.run(["git", "-C", package_root, "remote", "get-url", "origin"],
                                        capture_output=True, text=True, timeout=10)
                origin_url = origin.stdout.strip() if origin.returncode == 0 else ""
                allowed = ("github.com/frederickabrah/PyGitUp", "github.com/frederickabrah/pygitup")
                if not any(a.lower() in origin_url.lower() for a in allowed):
                    print_error(f"Refusing update: origin '{origin_url}' is not the official upstream.")
                    return
            except Exception as e:
                print_error(f"Could not verify origin: {e}")
                return
            # 1. Fetch + fast-forward only (no merge, no arbitrary pull).
            # Use cwd= instead of chdir so unexpected exceptions never strand
            # the process in the target repository.
            result = subprocess.run(
                ["git", "fetch", "--", "origin", "main"],
                cwd=package_root, capture_output=True, text=True,
            )
            if result.returncode != 0:
                print_error(f"Fetch Failed: {result.stderr.strip()}")
                return
            result = subprocess.run(
                ["git", "merge", "--ff-only", "origin/main"],
                cwd=package_root, capture_output=True, text=True,
            )

            if result.returncode == 0:
                print_success("Code successfully synchronized.")
                print_warning("Skipping automatic 'pip install -e .' for safety.")
                print_info("To complete update manually, run: pip install -e . --require-hashes (if hashes provided)")
                print_info("Please review 'git log origin/main --oneline -5' before installing.")
            else:
                print_error(f"Sync Failed (ff-only blocked to avoid overwrite): {result.stderr.strip()}")
        else:
            print_error("Installation is not a Git repository. Update via 'pip install --upgrade .'")
    except Exception as e:
        print_error(f"Update failed: {e}")
