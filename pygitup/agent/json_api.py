"""Structured, read-only capability API used by CLI --json and MCP tools.

Every function returns a plain dict with a stable shape. Credentials are
resolved from the active encrypted profile; callers never pass tokens.
All string values pass through the shared AI redaction boundary.
"""

import json
import os
from dataclasses import asdict, is_dataclass
from typing import Any, Dict, List

from ..core.config import get_github_token, get_github_username, load_config
from ..utils.ai_validator import sanitize_for_ai


def json_safe(value: Any) -> Any:
    """Convert arbitrary results into JSON-safe, redacted structures."""
    if is_dataclass(value) and not isinstance(value, type):
        value = asdict(value)
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [json_safe(item) for item in value]
    if isinstance(value, str):
        return sanitize_for_ai(value)
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    return sanitize_for_ai(str(value))


def emit(payload: Dict[str, Any]) -> None:
    """Print a color-free JSON document to stdout."""
    print(json.dumps(json_safe(payload), indent=2, sort_keys=True))


def _credentials():
    config = load_config(decrypt=True)
    return get_github_username(config), get_github_token(config), config


def _response_data(response):
    try:
        return response.json()
    except Exception as exc:
        return {"error": f"Invalid API response: {exc}"}


def _paginate(items: List[Any], offset: int, limit: int):
    page = items[offset:offset + limit]
    return {
        "total_count": len(items),
        "count": len(page),
        "offset": offset,
        "items": page,
        "has_more": offset + len(page) < len(items),
        "next_offset": offset + len(page) if offset + len(page) < len(items) else None,
    }


def repo_info(owner: str, repo: str) -> Dict[str, Any]:
    from ..github.api import get_repo_info

    _, token, _ = _credentials()
    response = get_repo_info(owner, repo, token)
    if response.status_code != 200:
        return {"ok": False, "error": f"GitHub returned HTTP {response.status_code}.", "status": response.status_code}
    data = _response_data(response)
    if not isinstance(data, dict):
        return {"ok": False, "error": "Unexpected repository payload."}
    return {
        "ok": True,
        "repo": {
            "full_name": data.get("full_name"),
            "description": data.get("description"),
            "private": data.get("private"),
            "default_branch": data.get("default_branch"),
            "stargazers_count": data.get("stargazers_count"),
            "forks_count": data.get("forks_count"),
            "open_issues_count": data.get("open_issues_count"),
            "language": data.get("language"),
            "updated_at": data.get("updated_at"),
            "html_url": data.get("html_url"),
        },
    }


def list_issues(owner: str, repo: str, state: str = "open", limit: int = 20, offset: int = 0) -> Dict[str, Any]:
    from ..github.api import get_issues

    if state not in ("open", "closed", "all"):
        return {"ok": False, "error": "state must be one of: open, closed, all."}
    limit = max(1, min(limit, 100))
    offset = max(0, offset)
    _, token, _ = _credentials()
    response = get_issues(owner, repo, token, state=state)
    if response.status_code != 200:
        return {"ok": False, "error": f"GitHub returned HTTP {response.status_code}.", "status": response.status_code}
    data = _response_data(response)
    if not isinstance(data, list):
        return {"ok": False, "error": "Unexpected issue payload."}
    issues = [
        {
            "number": item.get("number"),
            "title": item.get("title"),
            "state": item.get("state"),
            "html_url": item.get("html_url"),
            "updated_at": item.get("updated_at"),
        }
        for item in data if isinstance(item, dict)
    ]
    return {"ok": True, **_paginate(issues, offset, limit)}


def list_pull_requests(owner: str, repo: str, state: str = "open", limit: int = 20, offset: int = 0) -> Dict[str, Any]:
    from ..github.api import get_pull_requests

    if state not in ("open", "closed", "all"):
        return {"ok": False, "error": "state must be one of: open, closed, all."}
    limit = max(1, min(limit, 100))
    offset = max(0, offset)
    _, token, _ = _credentials()
    response = get_pull_requests(owner, repo, token, state=state)
    if response.status_code != 200:
        return {"ok": False, "error": f"GitHub returned HTTP {response.status_code}.", "status": response.status_code}
    data = _response_data(response)
    if not isinstance(data, list):
        return {"ok": False, "error": "Unexpected pull request payload."}
    prs = [
        {
            "number": item.get("number"),
            "title": item.get("title"),
            "state": item.get("state"),
            "html_url": item.get("html_url"),
            "draft": item.get("draft"),
            "updated_at": item.get("updated_at"),
        }
        for item in data if isinstance(item, dict)
    ]
    return {"ok": True, **_paginate(prs, offset, limit)}


def latest_release(owner: str, repo: str) -> Dict[str, Any]:
    from ..github.api import get_latest_release

    _, token, _ = _credentials()
    response = get_latest_release(owner, repo, token)
    if response.status_code == 404:
        return {"ok": True, "release": None}
    if response.status_code != 200:
        return {"ok": False, "error": f"GitHub returned HTTP {response.status_code}.", "status": response.status_code}
    data = _response_data(response)
    if not isinstance(data, dict):
        return {"ok": False, "error": "Unexpected release payload."}
    return {
        "ok": True,
        "release": {
            "tag_name": data.get("tag_name"),
            "name": data.get("name"),
            "published_at": data.get("published_at"),
            "html_url": data.get("html_url"),
        },
    }


def security_scan(directory: str = ".", include_deps: bool = False) -> Dict[str, Any]:
    from ..utils.security_enhanced import run_comprehensive_security_scan

    if not os.path.isdir(directory):
        return {"ok": False, "error": "Scan directory does not exist."}
    findings = run_comprehensive_security_scan(directory, include_deps=include_deps, use_ai=False)
    serialized = json_safe(findings)
    return {
        "ok": True,
        "directory": os.path.abspath(directory),
        "findings_count": len(serialized),
        "critical_count": sum(1 for f in serialized if f.get("severity") == "critical"),
        "findings": serialized,
    }


def token_status() -> Dict[str, Any]:
    from ..utils.token_manager import check_token_health

    username, token, _ = _credentials()
    if not token or not username:
        return {"ok": False, "error": "No GitHub credentials configured."}
    health = check_token_health(token, username)
    health.pop("fingerprint", None)
    return {"ok": True, "health": health}


def offline_status() -> Dict[str, Any]:
    _, _, config = _credentials()
    queue_file = config["scheduling"]["offline_queue_file"]
    if not os.path.exists(queue_file):
        return {"ok": True, "queue_file": queue_file, "entries": [], "queued_count": 0}
    try:
        with open(queue_file, "r", encoding="utf-8") as handle:
            entries = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        return {"ok": False, "error": f"Could not read offline queue: {exc}"}
    if not isinstance(entries, list):
        return {"ok": False, "error": "Offline queue is not a list."}
    queued = [entry for entry in entries if isinstance(entry, dict) and entry.get("status") == "queued"]
    return {
        "ok": True,
        "queue_file": queue_file,
        "total_count": len(entries),
        "queued_count": len(queued),
        "entries": [
            {"file": entry.get("file"), "message": entry.get("message"), "status": entry.get("status")}
            for entry in queued
        ],
    }


def sbom_formats() -> Dict[str, Any]:
    from ..utils.supply_chain import generate_sbom_cyclonedx, generate_sbom_spdx

    return {
        "ok": True,
        "formats": [
            {"id": "spdx", "generator": generate_sbom_spdx.__name__},
            {"id": "cyclonedx", "generator": generate_sbom_cyclonedx.__name__},
        ],
    }


def version_info() -> Dict[str, Any]:
    from .. import __version__
    from ..utils.update import is_newer

    return {
        "ok": True,
        "version": __version__,
        "comparator": {
            "2.4.7 > 2.4.6": is_newer("2.4.7", "2.4.6"),
            "2.4.7-beta.1 > 2.4.7": is_newer("2.4.7-beta.1", "2.4.7"),
        },
    }


def create_pull_request(
    owner: str,
    repo: str,
    title: str,
    head: str,
    base: str = "main",
    body: str = "",
    dry_run: bool = True,
    confirmation: str = "",
) -> Dict[str, Any]:
    """Create a pull request. Default dry-run; requires typed confirmation."""
    from ..github.api import create_pull_request as api_create_pull_request

    preview = {
        "owner": owner,
        "repo": repo,
        "title": title,
        "head": head,
        "base": base,
        "body": body,
    }
    if dry_run:
        return {"ok": True, "dry_run": True, "preview": preview}

    expected = f"CREATE PR {owner}/{repo}"
    if confirmation.strip() != expected:
        return {
            "ok": False,
            "policy": True,
            "error": f"Destructive action refused. Set confirmation to exactly '{expected}'.",
        }

    _, token, _ = _credentials()
    response = api_create_pull_request(owner, repo, token, title, head, base, body)
    if response.status_code not in (200, 201):
        return {"ok": False, "error": f"GitHub returned HTTP {response.status_code}.", "status": response.status_code}
    data = _response_data(response)
    return {
        "ok": True,
        "dry_run": False,
        "pull_request": {
            "number": data.get("number") if isinstance(data, dict) else None,
            "html_url": data.get("html_url") if isinstance(data, dict) else None,
        },
    }


def repository_health(owner: str, repo: str) -> Dict[str, Any]:
    from ..github.api import get_repo_info, get_issues
    from ..utils.analytics import calculate_health_score

    _, token, _ = _credentials()
    repo_response = get_repo_info(owner, repo, token)
    if repo_response.status_code != 200:
        return {"ok": False, "error": f"GitHub returned HTTP {repo_response.status_code}."}
    data = _response_data(repo_response)
    if not isinstance(data, dict):
        return {"ok": False, "error": "Unexpected repository payload."}
    issues_response = get_issues(owner, repo, token, state="all")
    issues = _response_data(issues_response) if issues_response.status_code == 200 else []
    if not isinstance(issues, list):
        issues = []
    open_issues = sum(1 for item in issues if isinstance(item, dict) and item.get("state") == "open")
    closed_issues = sum(1 for item in issues if isinstance(item, dict) and item.get("state") == "closed")
    score = calculate_health_score(
        data.get("stargazers_count", 0), data.get("forks_count", 0), open_issues, closed_issues
    )
    return {
        "ok": True,
        "repo": f"{owner}/{repo}",
        "health_score": score,
        "stargazers": data.get("stargazers_count"),
        "forks": data.get("forks_count"),
        "open_issues": open_issues,
        "closed_issues": closed_issues,
    }


def fork_intel(owner: str, repo: str) -> Dict[str, Any]:
    from ..github.api import get_repo_forks

    _, token, _ = _credentials()
    response = get_repo_forks(owner, repo, token)
    if response.status_code != 200:
        return {"ok": False, "error": f"GitHub returned HTTP {response.status_code}."}
    data = _response_data(response)
    forks = data if isinstance(data, list) else []
    owners = {}
    for item in forks:
        if isinstance(item, dict):
            login = (item.get("owner") or {}).get("login")
            if login:
                owners[login] = owners.get(login, 0) + 1
    return {"ok": True, "fork_count": len(forks), "top_owners": owners}


def commit_history(owner: str, repo: str, limit: int = 20) -> Dict[str, Any]:
    from ..github.api import get_commit_history

    limit = max(1, min(limit, 100))
    _, token, _ = _credentials()
    response = get_commit_history(owner, repo, token)
    if response.status_code != 200:
        return {"ok": False, "error": f"GitHub returned HTTP {response.status_code}."}
    data = _response_data(response)
    commits = data if isinstance(data, list) else []
    return {
        "ok": True,
        "count": min(limit, len(commits)),
        "commits": [
            {
                "sha": item.get("sha"),
                "message": (item.get("commit") or {}).get("message", "").splitlines()[0],
                "author": (item.get("author") or {}).get("login"),
            }
            for item in commits[:limit] if isinstance(item, dict)
        ],
    }


def repo_languages(owner: str, repo: str) -> Dict[str, Any]:
    from ..github.api import get_repo_languages

    _, token, _ = _credentials()
    response = get_repo_languages(owner, repo, token)
    if response.status_code != 200:
        return {"ok": False, "error": f"GitHub returned HTTP {response.status_code}."}
    data = _response_data(response)
    if not isinstance(data, dict):
        return {"ok": False, "error": "Unexpected languages payload."}
    total = sum(value for value in data.values() if isinstance(value, (int, float)))
    return {
        "ok": True,
        "languages": data,
        "total_bytes": total,
        "percentages": {
            key: round((value / total) * 100, 2) if total else 0.0
            for key, value in data.items() if isinstance(value, (int, float))
        },
    }


def security_alerts(owner: str, repo: str) -> Dict[str, Any]:
    from ..github.api import get_dependabot_alerts, get_secret_scanning_alerts

    _, token, _ = _credentials()
    dependabot = get_dependabot_alerts(owner, repo, token)
    secrets = get_secret_scanning_alerts(owner, repo, token)
    dep_data = _response_data(dependabot) if dependabot.status_code == 200 else []
    secret_data = _response_data(secrets) if secrets.status_code == 200 else []
    dep_list = dep_data if isinstance(dep_data, list) else []
    secret_list = secret_data if isinstance(secret_data, list) else []
    return {
        "ok": True,
        "dependabot_alerts": len(dep_list),
        "secret_scanning_alerts": len(secret_list),
        "open_dependabot_alerts": sum(
            1 for item in dep_list if isinstance(item, dict) and item.get("state") == "open"
        ),
        "open_secret_scanning_alerts": sum(
            1 for item in secret_list if isinstance(item, dict) and item.get("state") == "open"
        ),
    }


def workflow_list(owner: str, repo: str, limit: int = 20) -> Dict[str, Any]:
    from ..github.api import github_request

    limit = max(1, min(limit, 100))
    _, token, _ = _credentials()
    url = f"https://api.github.com/repos/{owner}/{repo}/actions/workflows"
    response = github_request("GET", url, token, params={"per_page": limit})
    if response.status_code != 200:
        return {"ok": False, "error": f"GitHub returned HTTP {response.status_code}."}
    data = _response_data(response)
    workflows = data.get("workflows", []) if isinstance(data, dict) else []
    return {
        "ok": True,
        "count": len(workflows),
        "workflows": [
            {"id": item.get("id"), "name": item.get("name"), "state": item.get("state")}
            for item in workflows if isinstance(item, dict)
        ],
    }


def gist_list(limit: int = 20) -> Dict[str, Any]:
    from ..github.api import github_request

    limit = max(1, min(limit, 100))
    _, token, _ = _credentials()
    response = github_request("GET", "https://api.github.com/gists", token, params={"per_page": limit})
    if response.status_code != 200:
        return {"ok": False, "error": f"GitHub returned HTTP {response.status_code}."}
    data = _response_data(response)
    gists = data if isinstance(data, list) else []
    return {
        "ok": True,
        "count": len(gists),
        "gists": [
            {"id": item.get("id"), "description": item.get("description"), "public": item.get("public")}
            for item in gists if isinstance(item, dict)
        ],
    }


def bulk_repos(limit: int = 20) -> Dict[str, Any]:
    from ..github.api import get_user_repos

    limit = max(1, min(limit, 100))
    _, token, _ = _credentials()
    response = get_user_repos(token)
    if response.status_code != 200:
        return {"ok": False, "error": f"GitHub returned HTTP {response.status_code}."}
    data = _response_data(response)
    repos = data if isinstance(data, list) else []
    return {
        "ok": True,
        **_paginate(
            [
                {"full_name": item.get("full_name"), "private": item.get("private"),
                 "stargazers_count": item.get("stargazers_count")}
                for item in repos if isinstance(item, dict)
            ],
            0, limit,
        ),
    }


JSON_MODES = {
    "repo-info": "repo_info",
    "security-scan": "security_scan",
    "token-health": "token_status",
    "supply-chain": "supply_chain",
    "generate-sbom": "sbom_formats",
    "offline-queue": "offline_status",
    "audit": "security_alerts",
    "analytics": "repository_health",
    "fork-intel": "fork_intel",
    "bulk-mgmt": "bulk_repos",
}


def _parse_repo_url(url):
    """Parse a GitHub URL without importing UI-dependent modules."""
    from urllib.parse import urlparse

    raw = (url or "").strip()
    if not raw:
        return None, None
    if "://" not in raw:
        raw = "https://" + raw
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    if host not in ("github.com", "www.github.com"):
        return None, None
    parts = [part for part in parsed.path.strip("/").split("/") if part]
    if len(parts) < 2:
        return None, None
    return parts[0], parts[1].removesuffix(".git")


def dispatch(mode: str, args) -> Dict[str, Any]:
    """Dispatch a CLI mode to its structured capability."""
    if mode == "repo-info":
        owner, repo = _parse_repo_url(getattr(args, "url", None) or "")
        if not owner or not repo:
            return {"ok": False, "error": "Provide a valid GitHub repository URL via --url."}
        return repo_info(owner, repo)
    if mode == "security-scan":
        return security_scan(getattr(args, "path", None) or ".")
    if mode == "token-health":
        return token_status()
    if mode == "supply-chain":
        from ..utils.supply_chain import run_supply_chain_scan
        return {"ok": True, "scan": json_safe(run_supply_chain_scan(output_sbom=False))}
    if mode == "generate-sbom":
        return sbom_formats()
    if mode == "offline-queue":
        return offline_status()
    if mode in ("audit", "analytics", "fork-intel"):
        owner, repo = _parse_repo_url(getattr(args, "url", None) or "")
        if not owner or not repo:
            return {"ok": False, "error": "Provide a valid GitHub repository URL via --url."}
        if mode == "audit":
            return security_alerts(owner, repo)
        if mode == "analytics":
            return repository_health(owner, repo)
        return fork_intel(owner, repo)
    if mode == "bulk-mgmt":
        return bulk_repos(getattr(args, "limit", 20))
    return {"ok": False, "error": f"Mode '{mode}' has no JSON capability."}
