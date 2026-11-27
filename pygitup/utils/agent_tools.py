import os
import re
import subprocess
import json
import glob
import concurrent.futures
from .ui import print_info, print_success, print_error, print_warning
from ..github.api import (
    create_repo, get_repo_info, create_issue, get_issues, 
    update_file, get_file_info, github_request, delete_repo_api,
    star_repo, follow_user
)
from ..core.config import load_config, get_github_username, get_github_token
from ..utils.validation import get_current_repo_context, is_safe_path

REFERENCE_CONTENT_END = "REFERENCE_CONTENT_END"

def read_file_tool(path):
    """Reads content from a local file."""
    if not is_safe_path(path):
        return {"error": "Security Violation: Access denied to path outside workspace."}
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            # Basic truncation logic for safety
            if len(content) > 100000: # 100KB limit
                return {"content": content[:100000], "is_truncated": True, "warning": "File truncated due to size."}
            return {"content": content}
    except Exception as e:
        return {"error": str(e)}

def _read_single_file_task(path):
    """Internal helper for parallel reading."""
    if not is_safe_path(path):
        return path, "Error: Security Violation"
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            if len(content) > 50000: # Smaller limit for batch read
                return path, content[:50000] + "\n[WARNING: File truncated in batch read]"
            return path, content
    except Exception as e:
        return path, f"Error: {e}"

def read_many_files_tool(include, exclude=None):
    """
    Reads multiple files using glob patterns.
    Optimized with parallel execution and structured formatting.
    """
    files_to_read = set()
    exclude = exclude or []
    
    # 1. Expand glob patterns
    for pattern in include:
        matches = glob.glob(pattern, recursive=True)
        for m in matches:
            if os.path.isfile(m):
                # Apply exclusions
                is_excluded = False
                for ex in exclude:
                    if glob.fnmatch.fnmatch(m, ex):
                        is_excluded = True
                        break
                if not is_excluded:
                    files_to_read.add(m)

    # 2. Parallel Reading
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        future_to_file = {executor.submit(_read_single_file_task, f): f for f in files_to_read}
        for future in concurrent.futures.as_completed(future_to_file):
            path, content = future.result()
            results[path] = content

    # 3. Structured Formatting for LLM
    llm_output = ""
    for path, content in sorted(results.items()):
        llm_output += f"--- {path} ---\n\n{content}\n\n"
    
    if llm_output:
        llm_output += f"\n{REFERENCE_CONTENT_END}"
    
    return {
        "content": llm_output,
        "files_processed": list(results.keys()),
        "status": "success" if results else "no_files_found"
    }

def create_git_checkpoint(message):
    """Creates a temporary git stash as a safety checkpoint."""
    try:
        # Check if it's a git repo
        if not os.path.isdir(".git"):
            return None

        # Create a stash with a specific message
        stash_msg = f"PyGitUp Checkpoint: {message}"
        # We use --include-untracked to ensure new files are also saved
        result = subprocess.run(["git", "stash", "push", "--include-untracked", "-m", stash_msg],
                       capture_output=True, text=True, check=True)
        
        # Verify checkpoint was created. Git writes this notice to stdout.
        combined_output = f"{result.stdout}\n{result.stderr}"
        if "No local changes to save" in combined_output:
            print_warning("No changes to checkpoint")
            return None
        
        # Immediately re-apply it so the workspace doesn't change,
        # but now we have a recovery point in 'git stash list'
        subprocess.run(["git", "stash", "apply", "stash@{0}"],
                       capture_output=True, text=True, check=True)
        
        # Verify stash exists
        stash_list = subprocess.run(["git", "stash", "list"],
                                   capture_output=True, text=True, check=True)
        if stash_msg in stash_list.stdout:
            return "stash@{0}"
        else:
            print_warning("Checkpoint created but not found in stash list")
            return None
    except subprocess.CalledProcessError as e:
        print_warning(f"Safety Checkpoint failed: {e.stderr if e.stderr else e}")
        return None
    except Exception as e:
        print_warning(f"Safety Checkpoint failed: {e}")
        return None

def write_file_tool(path, content, confirmed=False):
    """
    Writes content to a local file using an atomic operation.
    Prevents file corruption by writing to a temp file first.
    """
    if not confirmed:
        return {"error": "File writes require explicit user confirmation."}
    if not is_safe_path(path):
        return {"error": "Security Violation: Access denied to path outside workspace."}
    
    import tempfile
    import shutil
    
    abs_path = os.path.abspath(os.path.expanduser(path))
    dir_name = os.path.dirname(abs_path)
    os.makedirs(dir_name, exist_ok=True)
    
    # Safety Checkpoint before modification
    create_git_checkpoint(f"Before write to {path}")
    
    # Atomic write pattern
    fd, temp_path = tempfile.mkstemp(dir=dir_name, text=True)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(content)
        # Atomic replace
        shutil.move(temp_path, abs_path)
        return {"status": "success", "path": abs_path, "bytes": len(content)}
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return {"error": str(e)}

def list_files_tool(directory="."):
    """
    Lists files with metadata (size, modified time).
    Respects common ignore patterns automatically.
    """
    if not is_safe_path(directory):
        return {"error": "Security Violation: Access denied."}
        
    files_list = []
    ignore_list = [".git", "node_modules", "venv", "__pycache__", "dist", "build", ".pytest_cache"]
    
    try:
        for root, dirs, files in os.walk(directory):
            # Prune ignored directories
            dirs[:] = [d for d in dirs if d not in ignore_list]
            
            for f in files:
                fpath = os.path.join(root, f)
                try:
                    stats = os.stat(fpath)
                    files_list.append({
                        "path": os.path.relpath(fpath, directory),
                        "size_bytes": stats.st_size,
                        "modified": stats.st_mtime,
                        "type": "file" if os.path.isfile(fpath) else "dir"
                    })
                except: continue
                
                if len(files_list) > 1000: # Limit for safety
                    return {"files": files_list, "warning": "Truncated: too many files."}
                    
        return {"files": files_list, "total_count": len(files_list)}
    except Exception as e:
        return {"error": str(e)}

import shlex

_ALLOWED_GIT_SUBCOMMANDS = {"status", "log", "diff", "show", "rev-parse", "grep"}
_ALLOWED_SHELL_CMDS = {
    "git": _ALLOWED_GIT_SUBCOMMANDS,
    "pytest": set(),
    "pip": {"list", "show", "check"},
    "python": set(),
    "python3": set(),
    "ls": set(),
    "echo": set(),
}

_BLOCKED_GIT_OPTIONS = {
    "--upload-pack", "--receive-pack", "--open-files-in-pager", "--exec",
    "-c", "--config", "--force", "-f", "--hard", "--delete", "-D", "-d",
    "--move", "--output", "--no-index", "--ext-diff", "--textconv",
    "--paginate",
}

_PYTEST_SAFE_FLAGS = {
    "-q", "--quiet", "-v", "--verbose", "-x", "--exitfirst",
    "--disable-warnings", "--no-header", "--tb=short", "--tb=long",
    "--tb=line", "--tb=no", "--collect-only",
}


def _contains_path_escape(value):
    """Reject absolute, home-relative, and parent-traversal path arguments."""
    if not isinstance(value, str):
        return True
    if "\x00" in value or "\n" in value or "\r" in value:
        return True
    if os.path.isabs(value) or value.startswith("~"):
        return True
    return ".." in re.split(r"[\\/]+", value)


def _pytest_args_allowed(extra):
    for arg in extra:
        if arg.startswith("-"):
            if arg in _PYTEST_SAFE_FLAGS:
                continue
            if arg.startswith(("--maxfail=", "-k", "-m", "--durations=")):
                continue
            return False
        # Explicit file/node arguments import and execute repository code.
        return False
    return True


def _is_shell_allowed(args):
    if not args:
        return False, "Empty command."
    base = os.path.basename(args[0])
    if base not in _ALLOWED_SHELL_CMDS:
        return False, f"Command '{base}' not in allowlist. Allowed: git, pytest, pip list/show, python --version, ls."

    if base == "git":
        if len(args) < 2 or args[1] not in _ALLOWED_GIT_SUBCOMMANDS:
            return False, "Only read-only git subcommands allowed (status/log/diff/show/rev-parse/grep)."
        for arg in args[2:]:
            if arg in _BLOCKED_GIT_OPTIONS or arg.startswith(("--exec=", "--output=")):
                return False, f"Dangerous git option blocked: {arg}"
            if _contains_path_escape(arg) and not arg.startswith("-") and arg not in (".",):
                return False, f"Path outside workspace blocked: {arg}"

    elif base == "pip":
        if len(args) < 2 or args[1] not in _ALLOWED_SHELL_CMDS["pip"]:
            return False, "Only 'pip list/show/check' allowed."
        if any(_contains_path_escape(arg) for arg in args[2:] if not arg.startswith("-")):
            return False, "Path outside workspace blocked."

    elif base in ("python", "python3"):
        if args[1:] == ["--version"]:
            pass
        elif len(args) >= 3 and args[1] == "-m" and args[2] == "pytest" and _pytest_args_allowed(args[3:]):
            pass
        else:
            return False, "Python execution blocked except --version / -m pytest."

    elif base == "pytest":
        if not _pytest_args_allowed(args[1:]):
            return False, "Unsafe pytest arguments blocked."

    elif base in ("ls", "echo"):
        if any(_contains_path_escape(arg) for arg in args[1:] if not arg.startswith("-")):
            return False, "Path outside workspace blocked."

    # Block shell metachars even though shell=False (defense in depth for AI input).
    joined = " ".join(args)
    if any(c in joined for c in [";", "&&", "||", "`", "$(", "${", "|", ">", "<"]):
        return False, "Shell metacharacters blocked."
    return True, ""


def _shell_env():
    """Run repository code with a minimal, credential-free environment."""
    allowed = ("PATH", "HOME", "TMPDIR", "TEMP", "TMP", "LANG", "LC_ALL", "SYSTEMROOT")
    env = {name: os.environ[name] for name in allowed if name in os.environ}
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def run_shell_tool(command, is_background=False, confirmed=False):
    """Executes a shell command safely with background support (allowlist only)."""
    if not confirmed:
        return {"error": "Shell execution requires explicit user confirmation."}
    try:
        try:
            args = shlex.split(command)
        except Exception:
            return {"error": "Invalid command syntax."}
        if not args:
            return {"error": "Empty command."}
        allowed, reason = _is_shell_allowed(args)
        if not allowed:
            return {"error": f"Blocked: {reason}"}

        if is_background:
            # Run in background and return PID
            process = subprocess.Popen(
                args, shell=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, env=_shell_env(), start_new_session=True,
            )
            return {"status": "started", "pid": process.pid, "message": "Command running in background."}

        result = subprocess.run(
            args, shell=False, capture_output=True, text=True, timeout=60,
            env=_shell_env(), start_new_session=True,
        )
        
        stdout = result.stdout
        stderr = result.stderr
        
        # Optimization: Truncate massive outputs to prevent UI/API hangs
        limit = 10000 # 10KB limit
        if len(stdout) > limit:
            stdout = stdout[:limit] + "\n... [TRUNCATED: Output too large] ..."
        if len(stderr) > limit:
            stderr = stderr[:limit] + "\n... [TRUNCATED: Error too large] ..."
            
        return {"stdout": stdout, "stderr": stderr, "exit_code": result.returncode}
    except Exception as e:
        return {"error": str(e)}

# --- GITHUB TOOLS ---

def github_repo_tool(action, name, description="", private=True, confirmed=False):
    """Manages GitHub repositories (create, delete, info)."""
    if action in ("create", "delete") and not confirmed:
        return {"error": "Repository creation/deletion requires explicit user confirmation."}
    if not name or not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", name):
        return {"error": "Invalid repository name."}
    config = load_config()
    user = get_github_username(config)
    token = get_github_token(config)
    if action == "create":
        resp = create_repo(user, name, token, description, private)
        return {"status": resp.status_code, "data": resp.json() if resp.status_code in [200, 201] else resp.text}
    elif action == "delete":
        resp = delete_repo_api(user, name, token)
        return {"status": resp.status_code}
    elif action == "info":
        resp = get_repo_info(user, name, token)
        return {"status": resp.status_code, "data": resp.json() if resp.status_code == 200 else resp.text}
    return {"error": "Invalid action"}

def github_issue_tool(action, repo, title="", body="", number=None, state="open", confirmed=False):
    """Manages GitHub issues (list, create, comment, close)."""
    if action in ("create", "comment", "close") and not confirmed:
        return {"error": "Issue changes require explicit user confirmation."}
    config = load_config()
    user = get_github_username(config)
    token = get_github_token(config)
    if action == "list":
        resp = get_issues(user, repo, token, state=state)
        return {"status": resp.status_code, "data": resp.json() if resp.status_code == 200 else resp.text}
    elif action == "create":
        resp = create_issue(user, repo, token, title, body)
        return {"status": resp.status_code}
    elif action == "comment" and number:
        url = f"https://api.github.com/repos/{user}/{repo}/issues/{number}/comments"
        resp = github_request("POST", url, token, json={"body": body})
        return {"status": resp.status_code}
    elif action == "close" and number:
        url = f"https://api.github.com/repos/{user}/{repo}/issues/{number}"
        resp = github_request("PATCH", url, token, json={"state": "closed"})
        return {"status": resp.status_code}
    return {"error": "Invalid action"}

def github_social_tool(action, target, confirmed=False):
    """Handles social automation (starring, following)."""
    if not confirmed:
        return {"error": "Social actions require explicit user confirmation."}
    config = load_config()
    token = get_github_token(config)
    if action == "star":
        if "/" in target:
            owner, repo = target.split("/", 1)
            resp = star_repo(owner, repo, token)
            return {"status": resp.status_code}
        return {"error": "Target must be owner/repo"}
    elif action == "follow":
        resp = follow_user(target, token)
        return {"status": resp.status_code}
    return {"error": "Invalid action"}

def ask_user_tool(question):
    """Pauses the agent mission to ask the user for clarification or data."""
    # The TUI implementation of mentor_task will catch this tool name specifically
    return {"status": "pending_user_response", "question": question}

def search_code_tool(query, path="."):
    """Recursively searches for a string using git grep (optimized) or manual fallback."""
    if not query or len(query) > 500 or "\x00" in query or "\n" in query:
        return {"error": "Invalid query."}
    if not is_safe_path(path):
        return {"error": "Security Violation: Access denied."}
    # Try git grep first (faster, respects .gitignore)
    try:
        cmd = ["git", "grep", "-n", "--ignore-case", "--", query, "--", "."]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        if result.returncode == 0:
            return {"matches": result.stdout.splitlines()[:50], "method": "git_grep"}
    except: pass

    # Manual fallback
    matches = []
    try:
        for root, _, files in os.walk(path):
            if any(x in root for x in [".git", "node_modules", "venv", "__pycache__", "dist"]):
                continue
            for f in files:
                fpath = os.path.join(root, f)
                try:
                    with open(fpath, 'r', encoding='utf-8', errors='ignore') as file:
                        for i, line in enumerate(file, 1):
                            if query.lower() in line.lower():
                                matches.append(f"{fpath}:{i}:{line.strip()}")
                                if len(matches) > 50: break
                except: continue
            if len(matches) > 50: break
        return {"matches": matches, "method": "manual_scan"}
    except Exception as e:
        return {"error": str(e)}

def git_manager_tool(action, params=""):
    """Handles read-only Git inspection operations only."""
    _allowed = {"status", "branch", "log", "diff", "stash", "show", "rev-parse", "grep"}
    if action not in _allowed:
        return {"error": f"Git action '{action}' blocked. Allowed: {sorted(_allowed)}"}
    cmd = ["git", action]
    if params:
        try:
            extra = shlex.split(params)
        except Exception:
            return {"error": "Invalid params."}

        if action == "stash":
            # Only inspection is allowed; drop/pop/apply/clear mutate state.
            if not extra or extra[0] not in ("list", "show"):
                return {"error": "Only 'git stash list' and 'git stash show' are allowed."}
        if action == "branch":
            allowed_branch_flags = {"-a", "--all", "-r", "--remotes", "-v", "--verbose", "--list", "--show-current"}
            for arg in extra:
                if arg.startswith("-") and arg not in allowed_branch_flags:
                    return {"error": f"Branch mutation flag blocked: {arg}"}
                if not arg.startswith("-") and _contains_path_escape(arg):
                    return {"error": f"Path outside workspace blocked: {arg}"}

        blocked = ("--upload-pack", "--receive-pack", "--open-files-in-pager", "--exec", "-c", "--config")
        for arg in extra:
            if any(b in arg for b in blocked) or arg in _BLOCKED_GIT_OPTIONS:
                return {"error": f"Blocked git option: {arg}"}
            if not arg.startswith("-") and _contains_path_escape(arg) and arg != ".":
                return {"error": f"Path outside workspace blocked: {arg}"}
        cmd += extra
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return {"stdout": result.stdout[:10000], "stderr": result.stderr[:10000], "exit_code": result.returncode}
    except Exception as e:
        return {"error": str(e)}

def patch_file_tool(path, search_text, replace_text, confirmed=False):
    """
    Performs a targeted edit with robust whitespace handling.
    Normalizes indentation to ensure matching even if the model has minor spacing errors.
    """
    if not confirmed:
        return {"error": "File patches require explicit user confirmation."}
    if not is_safe_path(path):
        return {"error": "Security Violation: Access denied."}
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 1. Try exact match first
        if search_text in content:
            new_content = content.replace(search_text, replace_text)
        else:
            # 2. Try normalized whitespace match (Fuzzy)
            import re
            
            # Escape the search text for regex but then make whitespace flexible
            pattern = re.escape(search_text)
            # Replace escaped spaces with a regex that matches any whitespace
            pattern = re.sub(r'\\ ', r'\\s+', pattern)
            # Also handle escaped newlines/tabs if they exist in the escape
            pattern = re.sub(r'\\n', r'\\s+', pattern)
            pattern = re.sub(r'\\t', r'\\s+', pattern)
            
            matches = list(re.finditer(pattern, content))
            if len(matches) == 1:
                match = matches[0]
                new_content = content[:match.start()] + replace_text + content[match.end():]
            elif len(matches) > 1:
                return {"error": "Multiple matches found for fuzzy search. Be more specific."}
            else:
                return {"error": "Search block not found. Ensure the code snippet is accurate."}

        # Safety Checkpoint
        create_git_checkpoint(f"Before patch to {path}")

        # Atomic Write
        return write_file_tool(path, new_content, confirmed=True)
    except Exception as e:
        return {"error": str(e)}

def get_code_summary_tool(path="."):
    """Uses AST to map all classes and functions."""
    import ast
    if not is_safe_path(path):
        return {"error": "Security Violation: Access denied."}
    summary = []
    try:
        for root, _, files in os.walk(path):
            if any(x in root for x in [".git", "node_modules", "venv", "__pycache__"]): continue
            for f in files:
                if f.endswith(".py"):
                    fpath = os.path.join(root, f)
                    try:
                        with open(fpath, 'r', encoding='utf-8') as file:
                            tree = ast.parse(file.read())
                            funcs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
                            classes = [n.name for n in tree.body if isinstance(n, ast.ClassDef)]
                            summary.append({"file": fpath, "classes": classes, "functions": funcs})
                    except: continue
        return {"summary": summary}
    except Exception as e:
        return {"error": str(e)}

def persistence_tool(action, key, value=None, scope="session"):
    """
    Stores or retrieves state data across turns and sessions.
    Scopes: 'session' (ephemeral), 'fact' (long-term memory).
    """
    import time
    import re
    if not re.match(r'^[a-zA-Z0-9_.-]{1,64}$', key or ""):
        return {"error": "Invalid key."}
    if scope not in ("session", "fact"):
        return {"error": "Invalid scope."}
    if action == "set" and value is not None and len(str(value)) > 10000:
        return {"error": "Value too large."}
    # Both scopes are written to disk, so apply the secret guard to both.
    from .ai_validator import sanitize_for_ai
    secret_key_markers = ("token", "secret", "password", "api_key", "apikey", "auth")
    if action == "set":
        lowk = key.lower()
        if any(marker in lowk for marker in secret_key_markers):
            return {"error": "Refusing to persist potential secret."}
        if value is not None and sanitize_for_ai(str(value)) != str(value):
            return {"error": "Refusing to persist credential-shaped value."}
    config_dir = os.path.join(os.path.expanduser("~"), ".pygitup_config")
    os.makedirs(config_dir, mode=0o700, exist_ok=True)

    state_file = os.path.join(config_dir, "agent_memory.json")
    memory = {"session": {}, "facts": {}, "last_updated": time.time()}

    if os.path.exists(state_file):
        try:
            with open(state_file, 'r') as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                memory.update(loaded)
        except (json.JSONDecodeError, OSError):
            pass

    target = memory["facts"] if scope == "fact" else memory["session"]

    if action == "set":
        target[key] = value
        memory["last_updated"] = time.time()
        import tempfile
        fd, temp_path = tempfile.mkstemp(dir=config_dir, prefix=".agent-memory-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(memory, f, indent=4)
            if os.name != "nt":
                os.chmod(temp_path, 0o600)
            os.replace(temp_path, state_file)
            temp_path = None
        finally:
            if temp_path and os.path.exists(temp_path):
                os.unlink(temp_path)
        return {"status": "memory_updated", "scope": scope, "key": key}
    elif action == "get":
        return {"key": key, "value": target.get(key, "Not found"), "scope": scope}
    return {"error": "Invalid action"}

def read_file_range_tool(path, start_line, end_line):
    """Reads a specific range of lines from a file."""
    if not is_safe_path(path):
        return {"error": "Security Violation: Access denied."}
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
            return {"content": "".join(lines[start_line-1:end_line]), "range": [start_line, end_line]}
    except Exception as e:
        return {"error": str(e)}

def repo_audit_tool():
    """Provides a high-level summary of the repository status."""
    config = load_config()
    user = get_github_username(config)
    token = get_github_token(config)
    owner, repo = get_current_repo_context()
    if not owner or not repo: return {"error": "Not in a repository"}
    from ..github.api import get_issues, get_commit_history
    try:
        issues = get_issues(owner, repo, token, state="open").json()[:5]
        commits = get_commit_history(owner, repo, token).json()[:5]
        return {
            "repo": f"{owner}/{repo}",
            "open_issues_count": len(issues),
            "recent_issues": [{"number": i['number'], "title": i['title']} for i in issues],
            "recent_commits": [c['commit']['message'][:50] for c in commits]
        }
    except Exception as e:
        return {"error": str(e)}

def _is_url_allowed(url):
    """SSRF guard: https only, no private/metadata hosts."""
    try:
        from urllib.parse import urlparse
        import ipaddress
        import socket
        p = urlparse(url)
        if p.scheme != "https":
            return False, "Only https:// allowed."
        host = (p.hostname or "").lower()
        if not host or host in ("localhost",) or host.endswith(".local"):
            return False, "Local hosts blocked."
        if host in ("169.254.169.254", "metadata.google.internal"):
            return False, "Cloud metadata blocked."
        # Block userinfo (user:pass@host)
        if p.username or p.password:
            return False, "Userinfo in URL blocked."
        # Resolve and block private ranges
        try:
            ip_str = socket.gethostbyname(host)
            ip = ipaddress.ip_address(ip_str)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
                return False, "Private/reserved IP blocked."
        except Exception:
            return False, "DNS resolution failed."
        if len(url) > 2048:
            return False, "URL too long."
        return True, ""
    except Exception as e:
        return False, str(e)

def fetch_web_content_tool(url, confirmed=False):
    """Fetches and cleans text content from a URL (SSRF-guarded)."""
    if not confirmed:
        return {"error": "Web fetches require explicit user confirmation."}
    try:
        ok, reason = _is_url_allowed(url)
        if not ok:
            return {"error": f"URL blocked: {reason}"}
        import requests
        from bs4 import BeautifulSoup
        resp = requests.get(url, timeout=15, verify=True, allow_redirects=False)
        if resp.status_code in (301, 302, 303, 307, 308):
            return {"error": "Redirects blocked for safety."}
        soup = BeautifulSoup(resp.text, 'html.parser')
        for s in soup(["script", "style"]): s.extract()
        return {"url": url, "content": soup.get_text(separator=' ', strip=True)[:10000]}
    except Exception as e:
        return {"error": str(e)}

def get_environment_info_tool():
    """Returns details about the local dev environment."""
    import sys
    import platform
    return {
        "os": platform.system(),
        "os_release": platform.release(),
        "python_version": sys.version,
        "cwd": os.getcwd()
    }

# Schema definitions for Gemini Function Calling
AGENT_TOOLS_SPEC = [
    {
        "name": "fetch_web_content",
        "description": "Examine the technical content of a webpage or documentation URL. Use this to research libraries or API usage.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "The full HTTP/HTTPS URL to fetch."}
            },
            "required": ["url"]
        }
    },
    {
        "name": "get_environment_info",
        "description": "Retrieve the current system state, including OS type and current working directory. Essential for understanding where you are executing.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "repo_audit",
        "description": "Perform a high-level reconnaissance of the current repository. Returns recent commits and open issues to help plan your next steps.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "read_file_range",
        "description": "Read a specific window of lines from a file. Useful for large files where you only need to examine a specific function or class.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path to the file."},
                "start_line": {"type": "integer", "description": "First line to read (1-indexed)."},
                "end_line": {"type": "integer", "description": "Last line to read."}
            },
            "required": ["path", "start_line", "end_line"]
        }
    },
    {
        "name": "persistence",
        "description": "Save or load task-specific state variables. Use this to 'remember' complex multi-step plans across several turns or store permanent facts.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["get", "set"], "description": "Whether to retrieve or store a value."},
                "key": {"type": "string", "description": "The unique identifier for the state data."},
                "value": {"type": "string", "description": "The data to store (only for 'set' action)."},
                "scope": {"type": "string", "enum": ["session", "fact"], "description": "Scope of memory. 'session' is turn-based, 'fact' is permanent across all sessions."}
            },
            "required": ["action", "key"]
        }
    },
    {
        "name": "ask_user",
        "description": "Stop the current automated process to ask the user a specific question. Use this for clarifying requirements or requesting missing data.",
        "parameters": {
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "The question to present to the user."}
            },
            "required": ["question"]
        }
    },
    {
        "name": "read_many_files",
        "description": "Read the content of multiple files using glob patterns. Highly efficient for gathering context across several modules in one turn. Supports inclusions and exclusions.",
        "parameters": {
            "type": "object",
            "properties": {
                "include": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "An array of glob patterns or paths to include. Examples: ['src/**/*.py', 'README.md']"
                },
                "exclude": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional array of glob patterns to exclude. Example: ['**/test_*.py']"
                }
            },
            "required": ["include"]
        }
    },
    {
        "name": "read_file",
        "description": "Read the complete source code of a file. Use this after list_files to understand implementation details.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path to the file."}
            },
            "required": ["path"]
        }
    },
    {
        "name": "write_file",
        "description": "Create a new file or completely overwrite an existing one with new content. Use for new modules or complete refactors.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path where the file should be saved."},
                "content": {"type": "string", "description": "The full text content of the file."}
            },
            "required": ["path", "content"]
        }
    },
    {
        "name": "patch_file",
        "description": "Apply a precision edit to a file by replacing a specific text block. This is safer and more efficient than write_file for small changes.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path to the file."},
                "search_text": {"type": "string", "description": "The exact block of text currently in the file that you want to change."},
                "replace_text": {"type": "string", "description": "The new text that should replace search_text."}
            },
            "required": ["path", "search_text", "replace_text"]
        }
    },
    {
        "name": "get_code_summary",
        "description": "Generate an AST-based map of the project structure. Identify all classes and functions defined in the directory tree.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory to summarize (defaults to current)."}
            }
        }
    },
    {
        "name": "list_files",
        "description": "Explore the project structure by listing all files in a directory. Essential first step for any task.",
        "parameters": {
            "type": "object",
            "properties": {
                "directory": {"type": "string", "description": "The directory to list (defaults to current)."}
            }
        }
    },
    {
        "name": "run_shell",
        "description": "Execute a shell command. Use this for running tests, installing dependencies, or complex git commands not covered by git_manager.",
        "parameters": {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "The full bash command to execute."},
                "is_background": {"type": "boolean", "description": "If true, the command will run in the background and return a PID."}
            },
            "required": ["command"]
        }
    },
    {
        "name": "search_code",
        "description": "Search for a specific string or pattern across the entire codebase. Use this to find where a function is called or a variable is defined.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The text pattern to search for."}
            },
            "required": ["query"]
        }
    },
    {
        "name": "git_manager",
        "description": "Perform standard Git operations. Use for branch management, status checks, and stashing.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "The git subcommand (status, branch, stash, checkout)."},
                "params": {"type": "string", "description": "Arguments for the git subcommand."}
            },
            "required": ["action"]
        }
    },
    {
        "name": "github_repo",
        "description": "Interact with GitHub repositories. Create new repos, delete existing ones, or fetch remote metadata.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["create", "delete", "info"], "description": "The repository operation to perform."},
                "name": {"type": "string", "description": "Name of the repository."},
                "description": {"type": "string", "description": "Description for the repository."},
                "private": {"type": "boolean", "description": "Whether the repo should be private."}
            },
            "required": ["action", "name"]
        }
    },
    {
        "name": "github_issue",
        "description": "Manage GitHub issues and comments. Use this to track bugs, suggest features, or communicate within a repo.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["list", "create", "comment", "close"], "description": "The issue operation."},
                "repo": {"type": "string", "description": "Repository name (full or just the name if owned by user)."},
                "title": {"type": "string", "description": "Issue title."},
                "body": {"type": "string", "description": "Description or comment body."},
                "number": {"type": "integer", "description": "Issue number (required for comment/close)."},
                "state": {"type": "string", "description": "Filter state (open/closed/all)."}
            },
            "required": ["action", "repo"]
        }
    },
    {
        "name": "github_social",
        "description": "Perform social interactions on GitHub. Use this to star important repositories or follow relevant users.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["star", "follow"], "description": "Social action to take."},
                "target": {"type": "string", "description": "owner/repo for starring, or username for following."}
            },
            "required": ["action", "target"]
        }
    }
]

def execute_agent_tool(name, arguments, confirmed=False):
    """Dispatcher for tool execution.

    ``confirmed`` must only be True after an explicit user approval in the UI.
    Destructive GitHub and network operations refuse to run without it.
    """
    if name == "read_file":
        return read_file_tool(arguments.get("path"))
    elif name == "read_many_files":
        return read_many_files_tool(arguments.get("include", []), arguments.get("exclude"))
    elif name == "read_file_range":
        return read_file_range_tool(arguments.get("path"), arguments.get("start_line"), arguments.get("end_line"))
    elif name == "fetch_web_content":
        return fetch_web_content_tool(arguments.get("url"), confirmed=confirmed)
    elif name == "get_environment_info":
        return get_environment_info_tool()
    elif name == "repo_audit":
        return repo_audit_tool()
    elif name == "persistence":
        return persistence_tool(arguments.get("action"), arguments.get("key"), arguments.get("value"), arguments.get("scope", "session"))
    elif name == "write_file":
        return write_file_tool(arguments.get("path"), arguments.get("content"), confirmed=confirmed)
    elif name == "patch_file":
        return patch_file_tool(
            arguments.get("path"), arguments.get("search_text"),
            arguments.get("replace_text"), confirmed=confirmed,
        )
    elif name == "get_code_summary":
        return get_code_summary_tool(arguments.get("path", "."))
    elif name == "list_files":
        return list_files_tool(arguments.get("directory", "."))
    elif name == "run_shell":
        return run_shell_tool(
            arguments.get("command"),
            arguments.get("is_background", False),
            confirmed=confirmed,
        )
    elif name == "ask_user":
        return ask_user_tool(arguments.get("question"))
    elif name == "search_code":
        return search_code_tool(arguments.get("query"), arguments.get("path", "."))
    elif name == "git_manager":
        return git_manager_tool(arguments.get("action"), arguments.get("params", ""))
    elif name == "github_repo":
        return github_repo_tool(arguments.get("action"), arguments.get("name"), arguments.get("description", ""), arguments.get("private", True), confirmed=confirmed)
    elif name == "github_issue":
        return github_issue_tool(arguments.get("action"), arguments.get("repo"), arguments.get("title", ""), arguments.get("body", ""), arguments.get("number"), arguments.get("state", "open"), confirmed=confirmed)
    elif name == "github_social":
        return github_social_tool(arguments.get("action"), arguments.get("target"), confirmed=confirmed)
    else:
        return {"error": f"Tool '{name}' not found."}
