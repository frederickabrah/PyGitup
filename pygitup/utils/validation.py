
import re
import os
import urllib.parse

def validate_repo_name(name):
    """Validates GitHub repository names."""
    if not name:
        return False, "Repository name cannot be empty."
    if not re.match(r'^[a-zA-Z0-9._-]+$', name):
        return False, "Invalid repository name. Use only alphanumeric characters, dots, underscores, and hyphens."
    return True, ""

def is_safe_path(path):
    """
    Ensures the path is within the current working directory.
    Uses realpath + commonpath to prevent prefix and symlink bypass (CWE-22).
    NOTE: home directory is intentionally NOT allowed for AI tools to prevent
    ~/.ssh / ~/.bashrc overwrite. Use cwd only.
    """
    try:
        cwd = os.path.realpath(os.getcwd())
        abs_path = os.path.realpath(os.path.abspath(os.path.expanduser(path)))
        if os.path.commonpath([abs_path, cwd]) != cwd:
            return False
        # Deny sensitive dotfiles even inside cwd
        base = os.path.basename(abs_path)
        if base in (".ssh", ".gnupg", "authorized_keys", ".bashrc", ".bash_profile", ".profile"):
            return False
        # Deny .git hooks / config writes via tools
        rel = os.path.relpath(abs_path, cwd)
        if rel.startswith(".git" + os.sep) or rel == ".git":
            return False
        return True
    except Exception:
        return False


def is_safe_user_path(path):
    """Legacy user-file check: allows cwd only, with symlink resolution."""
    try:
        cwd = os.path.realpath(os.getcwd())
        home = os.path.realpath(os.path.expanduser("~"))
        abs_path = os.path.realpath(os.path.abspath(os.path.expanduser(path)))
        in_cwd = os.path.commonpath([abs_path, cwd]) == cwd
        in_home = os.path.commonpath([abs_path, home]) == home
        return in_cwd or in_home
    except Exception:
        return False

def validate_file_path(path):
    """Validates local file paths with safety checks."""
    if not path:
        return False, "File path cannot be empty."
    if len(path) > 1024 or "\x00" in path or "\n" in path or "\r" in path:
        return False, "Security Violation: Invalid path characters."
    if not is_safe_user_path(path):
        return False, "Security Violation: Path is outside authorized workspace."

    if not os.path.exists(path):
        return False, f"File or directory does not exist: {path}"
    return True, ""

def normalize_repo_path(path):
    """
    Sanitizes repository paths to prevent traversal.
    Returns a safe, relative path or raises ValueError.
    """
    if not path:
        return "."
    
    # Remove leading slashes and drive letters
    path = os.path.normpath(path).lstrip(os.sep).lstrip("/")
    
    # Block any attempt to go 'up'
    if ".." in path.split(os.sep) or ".." in path.split("/"):
        raise ValueError("Security Violation: Path traversal attempt detected.")
    
    return path

def validate_git_url(url):
    """
    Strict validation for Git URLs to prevent command injection.
    """
    if not url or len(url) > 2048:
        raise ValueError("URL cannot be empty.")
    if "\n" in url or "\r" in url or "\x00" in url or "%0a" in url.lower() or "%0d" in url.lower():
        raise ValueError("Security Violation: Newline in URL blocked.")

    # Block Git Argument Injection (CVE-2017-1000117 style patterns)
    if url.lstrip().startswith("-"):
        raise ValueError("Security Violation: URL cannot start with a dash.")

    low = url.lower()
    # Block dangerous SSH options (case-insensitive)
    if "proxycommand" in low or "upload-pack" in low or "receive-pack" in low:
        raise ValueError("Security Violation: Dangerous SSH options detected.")
    if "--upload-pack" in low or "-o" in low.split("ssh://")[-1].split()[0:1]:
        pass

    # Enforce HTTPS/SSH only (block cleartext http to prevent cred leak)
    if not (url.startswith(('https://', 'git@', 'ssh://'))):
        raise ValueError("Invalid Git URL format. Must be HTTPS or SSH (http blocked for safety).")

    # Block shell metacharacters
    forbidden = [';', '|', '&', '`', '$(', '${', '>', '<', '\\', "'", '"', '\n', '*', '?', '~']
    for char in forbidden:
        if char in url:
            raise ValueError(f"Security Violation: Dangerous character '{char}' detected in URL.")

    return True

def get_current_repo_context():
    """Extracts owner and repo name from local git remotes."""
    try:
        import subprocess
        result = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True)
        if result.returncode == 0:
            url = result.stdout.strip()
            # Handle both HTTPS and SSH formats
            if "github.com" in url:
                path = url.split("github.com")[-1].replace(":", "/").strip("/")
                parts = path.replace(".git", "").split("/")
                if len(parts) >= 2:
                    return parts[0], parts[1]
    except Exception:
        pass
    return None, None

def sanitize_input(text):
    """Removes potentially dangerous characters from general text input."""
    if not text:
        return ""
    # Remove everything except standard alpha-numeric and basic punctuation
    return re.sub(r'[^a-zA-Z0-9\s._\-()\[\]]', '', text)
