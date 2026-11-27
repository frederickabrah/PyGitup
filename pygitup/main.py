import sys
import os

from .core.args import create_parser
from .core.config import load_config, get_github_username, get_github_token, configuration_wizard, list_profiles, set_active_profile, get_active_profile_path, check_crypto_installed
from .project.project_ops import upload_project_directory, upload_single_file, upload_batch_files, update_multiple_repos, manage_bulk_repositories, migrate_repository
from .project.templates import create_project_from_template
from .github.releases import create_release_tag
from .project.issues import scan_todos, list_and_triage_issues
from .utils.offline import queue_offline_commit, process_offline_queue
from .git.push import smart_push
from .project.docs import generate_documentation
from .utils.analytics import generate_analytics
from .utils.ai import ai_commit_workflow, list_available_ai_models
from .utils.security import run_audit
from .utils.security_enhanced import run_comprehensive_security_scan, get_security_report, AUDIT_LOGGER, AuditEventType
from .utils.token_manager import display_token_health_report
from .utils.supply_chain import run_supply_chain_scan, generate_sbom_spdx, generate_sbom_cyclonedx
from .github.ssh_ops import setup_ssh_infrastructure
from .utils.banner import show_banner
from .utils.ui import display_menu, print_error, print_success, print_info, console, print_header, print_warning
from .utils.update import check_for_updates
from .utils.hooks import install_pre_commit_hook, uninstall_pre_commit_hook

# Interactive-only features pull in questionary/textual. A pre-commit hook
# must still be able to run --mode security-scan without those extras. Each
# import is isolated so one missing extra does not disable every mode.
def _unavailable(feature, error):
    def _fail(*args, **kwargs):
        print_error(
            f"{feature} unavailable ({error}). "
            "Install all requirements with: pip install -r requirements.txt"
        )
    return _fail


try:
    from .github.pull_requests import manage_pull_requests, request_code_review
except ImportError as exc:
    manage_pull_requests = request_code_review = _unavailable("Pull requests", exc)

try:
    from .git.branch import manage_branches
except ImportError as exc:
    manage_branches = _unavailable("Branch management", exc)

try:
    from .git.stash import manage_stashes
except ImportError as exc:
    manage_stashes = _unavailable("Stash management", exc)

try:
    from .git.tag import manage_tags
except ImportError as exc:
    manage_tags = _unavailable("Tag management", exc)

try:
    from .git.cherry_pick import cherry_pick_commit
except ImportError as exc:
    cherry_pick_commit = _unavailable("Cherry-pick", exc)

try:
    from .github.gists import manage_gists
except ImportError as exc:
    manage_gists = _unavailable("Gists", exc)

try:
    from .github.webhooks import manage_webhooks
except ImportError as exc:
    manage_webhooks = _unavailable("Webhooks", exc)

try:
    from .github.actions import manage_actions
except ImportError as exc:
    manage_actions = _unavailable("Actions", exc)

try:
    from .github.repo import manage_repo_visibility, delete_repository
except ImportError as exc:
    manage_repo_visibility = delete_repository = _unavailable("Repository management", exc)

try:
    from .github.repo_info import get_detailed_repo_info, get_fork_intelligence, parse_github_url
except ImportError as exc:
    get_detailed_repo_info = get_fork_intelligence = _unavailable("Repository info", exc)
    parse_github_url = lambda url: (None, None)

try:
    from .ui.app import run_tui
except ImportError as exc:
    run_tui = _unavailable("TUI", exc)

# =============================================================================
# INLINE HELP SYSTEM
# =============================================================================

HELP_TEXTS = {
    # Core Operations (1-4)
    "project": "Upload entire project directory to GitHub. Initializes git repo, creates GitHub repo, and pushes all files.",
    "file": "Upload a single file to an existing GitHub repository.",
    "batch": "Upload multiple files to GitHub in one operation.",
    "template": "Create a new project from a template (React, Django, Rust, etc.).",
    
    # GitHub Operations (5-9, 19-22, 24-29)
    "release": "Create a new GitHub release with version tag and changelog.",
    "multi-repo": "Update the same file across multiple repositories.",
    "scan-todos": "Scan codebase for TODO/FIXME comments and create GitHub issues.",
    "offline-queue": "Queue commits for later upload when offline.",
    "process-queue": "Process and upload queued offline commits.",
    "request-review": "Request code review on a pull request.",
    "smart-push": "Intelligently squash meaningless commits before pushing.",
    "generate-docs": "Auto-generate documentation from code.",
    "analytics": "Generate collaboration and repository analytics.",
    "branch": "Manage Git branches (list, create, delete, switch).",
    "stash": "Manage Git stashes (save, list, apply, pop).",
    "tag": "Manage Git tags (list, create, delete).",
    "cherry-pick": "Apply a specific commit from another branch.",
    "gist": "Create and manage GitHub Gists.",
    "webhook": "Manage repository webhooks.",
    "actions": "Manage GitHub Actions workflows.",
    "pr": "Manage Pull Requests (list, create, merge).",
    "visibility": "Change repository visibility (public/private).",
    "repo-info": "Get detailed information about a GitHub repository.",
    "delete-repo": "Delete a GitHub repository (IRREVERSIBLE!).",
    "bulk-mgmt": "View and manage all your repositories with health scores.",
    "migrate": "Migrate/mirror a repository from GitLab, Bitbucket, etc.",
    "fork-intel": "Analyze fork network and community contributions.",
    
    # AI Features (30-32, 40)
    "ai-commit": "Generate semantic commit messages using AI.",
    "ai-diagnostic": "List available AI models for code assistance.",
    "ssh-setup": "Generate and upload SSH keys for authentication.",
    "issue-triage": "AI-powered issue analysis and prioritization.",
    
    # Security Features (23, 35-39, 41-45)
    "audit": "Run comprehensive security audit (local + GitHub).",
    "security-scan": "Enhanced SAST scan with 60+ secret patterns.",
    "token-health": "Check GitHub token health and expiration.",
    "supply-chain": "Scan dependencies for vulnerabilities.",
    "generate-sbom": "Generate Software Bill of Materials (SPDX/CycloneDX).",
    "rotate-token": "Rotate GitHub token securely.",
    "undo-commit": "Undo last commit while preserving changes.",
    "purge-file": "Remove a file from entire git history.",
    "purge-string": "Remove sensitive string from git history.",
    "edit-history": "Interactive commit history editor.",
    "remediation-help": "Show help for remediation operations.",
    "install-hook": "Install pre-commit security scan hook.",
    "uninstall-hook": "Uninstall pre-commit security scan hook.",
    "remediate-secrets": "Automatic workflow to find and fix leaked secrets.",
    
    # Tools & Misc (14, 31, 33-34)
    "configure": "Configure PyGitUp credentials and settings.",
    "accounts": "Manage multiple GitHub accounts/profiles.",
    "tui": "Launch the Text User Interface dashboard.",
    "agent-eval": "Run the ten read-only agent-surface evals and emit JSON.",
    "mcp-server": "Run the optional MCP server over stdio (requires the mcp package).",
}

def show_help_for_mode(mode):
    """Show detailed help for a specific mode."""
    if mode in HELP_TEXTS:
        print_header(f"Help: {mode.replace('-', ' ').title()}")
        print_info(HELP_TEXTS[mode])
        print("\n💡 Tip: Use --help flag with CLI commands for more details.")
    else:
        print_warning(f"No help available for: {mode}")

# Modes that call the GitHub API and therefore need credentials.
GITHUB_MODES = {
    "project", "file", "batch", "template", "release", "multi-repo",
    "scan-todos", "process-queue", "request-review", "smart-push",
    "generate-docs", "analytics", "gist", "webhook", "actions", "pr",
    "audit", "visibility", "repo-info", "delete-repo", "bulk-mgmt",
    "migrate", "fork-intel", "ssh-setup", "issue-triage",
}

# Modes that need decrypted secrets (GitHub token or AI key). Everything
# else can run without prompting for the vault password.
SECRET_MODES = GITHUB_MODES | {
    "ai-commit", "security-scan", "ai-diagnostic", "token-health",
    "rotate-token", "tui", "accounts",
}


def show_manual():
    """Print the local manual summary."""
    print_header("PyGitUp User Manual")
    manual_path = "USER_MANUAL.md"
    if os.path.exists(manual_path):
        print_success(f"Manual found at: {manual_path}")
        print("\n📘 Full manual available at: USER_MANUAL.md")
        print("\nQuick Reference:")
        print("  • Core: Options 1-4 (Upload/Create)")
        print("  • Git: Options 15-18 (Branch/Stash/Tag)")
        print("  • GitHub: Options 19-22, 24-29")
        print("  • Security: Options 23, 35-39, 41-45")
        print("  • AI: Options 30-32, 40")
        print("\n💡 Tip: Use Option H for feature-specific help")
        print("📖 Full manual: USER_MANUAL.md")
    else:
        print_error("Manual file not found")


def ensure_github_credentials(config, args, mode):
    """Load credentials, running the setup wizard only for GitHub modes."""
    username = get_github_username(config)
    token = get_github_token(config)
    if username and token:
        return config, username, token
    if mode not in GITHUB_MODES:
        return config, username, token

    print_info("No GitHub credentials found. Starting initial setup...")
    configuration_wizard()
    config = load_config(args.config, decrypt=True)
    return config, get_github_username(config), get_github_token(config)


def main():
    """Main function to orchestrate the process."""
    try:
        non_interactive = os.environ.get("PYGITUP_NON_INTERACTIVE") == "1"
        if not non_interactive:
            show_banner()
            check_for_updates()

        # Smart Start: Check if we are in a git repo. Hooks and CI have no TTY.
        if (
            not non_interactive
            and not os.path.isdir(".git")
            and not any(arg in sys.argv for arg in ["--help", "init", "clone", "migrate", "template"])
        ):
            print_info("You are not currently in a Git repository.")
            target_path = input("📂 Enter the path to your project (or Enter to stay here): ").strip()
            if target_path:
                # Security: realpath + restrict to home/cwd, block null/newline
                if "\x00" in target_path or "\n" in target_path or len(target_path) > 1024:
                    print_error("Invalid directory.")
                else:
                    from pygitup.utils.validation import is_safe_user_path as _safe
                    target_path = os.path.abspath(os.path.expanduser(target_path))
                    if not _safe(target_path):
                        print_error("Security Violation: Path outside authorized workspace.")
                        target_path = ""
                if target_path and os.path.isdir(target_path):
                    try:
                        os.chdir(target_path)
                        print_success(f"Switched context to: {os.getcwd()}")
                    except Exception as e:
                        print_error(f"Could not switch directory: {e}")
                else:
                    print_error(f"Invalid or inaccessible directory: {target_path}")

        # Parse command line arguments
        parser = create_parser()
        args = parser.parse_args()

        # Positional subcommands (`pygitup branch list`) are real modes. Without
        # this mapping they silently opened the interactive menu instead.
        if not args.mode and getattr(args, "subcommand", None):
            args.mode = args.subcommand

        # Handle manual/help modes immediately - no config needed
        if args.mode == "manual":
            show_manual()
            sys.exit(0)

        if args.mode == "help":
            show_help_for_mode("")
            sys.exit(0)

        # Load configuration without decrypting secrets. Local-only modes must
        # not be blocked by a credential prompt.
        config = load_config(args.config, decrypt=False)
        check_crypto_installed()

        github_username = get_github_username(config)
        github_token = ""

        # Persistent loop for interactive mode
        is_interactive = not args.mode
        offline_queue_done = False

        while True:
            # Determine mode
            mode = args.mode
            if not mode:
                menu_options = {
                    '1': ("Upload/update a whole project directory", "project"),
                    '2': ("Upload/update a single file", "file"),
                    '3': ("Batch upload multiple files", "batch"),
                    '4': ("Create project from template", "template"),
                    '5': ("Create GitHub release", "release"),
                    '6': ("Update file in multiple repositories", "multi-repo"),
                    '7': ("Scan for TODOs and create issues", "scan-todos"),
                    '8': ("Queue commit for offline", "offline-queue"),
                    '9': ("Process offline commit queue", "process-queue"),
                    '10': ("Request code review", "request-review"),
                    '11': ("Smart push with commit squashing", "smart-push"),
                    '12': ("Generate documentation", "generate-docs"),
                    '13': ("Generate collaboration analytics", "analytics"),
                    '14': ("Run the configuration wizard", "configure"),
                    '15': ("Manage branches", "branch"),
                    '16': ("Manage stashes", "stash"),
                    '17': ("Manage tags", "tag"),
                    '18': ("Cherry-pick a commit", "cherry-pick"),
                    '19': ("Manage Gists", "gist"),
                    '20': ("Manage Webhooks", "webhook"),
                    '21': ("Manage GitHub Actions", "actions"),
                    '22': ("Manage Pull Requests", "pr"),
                    '23': ("Run security audit (Local + GitHub)", "audit"),
                    '24': ("Change repository visibility", "visibility"),
                    '25': ("Get repository info from URL", "repo-info"),
                    '26': ("Delete GitHub repository", "delete-repo"),
                    '27': ("Bulk Repository Management & Health", "bulk-mgmt"),
                    '28': ("Migrate/Mirror Repository from any source", "migrate"),
                    '29': ("Network & Fork Intelligence (OSINT)", "fork-intel"),
                    '30': ("AI-Powered Semantic Commit", "ai-commit"),
                    '31': ("Manage Accounts (Switch/Add/List)", "accounts"),
                    '32': ("AI Diagnostic (List Available Models)", "ai-diagnostic"),
                    '33': ("SSH Key Infrastructure Manager", "ssh-setup"),
                    '34': ("Launch TUI Dashboard", "tui"),
                    '35': ("🔒 Enhanced Security Scan (SAST + Secrets)", "security-scan"),
                    '36': ("🔐 Token Health & Rotation", "token-health"),
                    '37': ("📦 Supply Chain Security Scan", "supply-chain"),
                    '38': ("📄 Generate SBOM (Software Bill of Materials)", "generate-sbom"),
                    '39': ("🔄 Rotate GitHub Token", "rotate-token"),
                    '40': ("📋 Interactive Issue Triage & AI Analysis", "issue-triage"),
                    '41': ("↩️  Undo Last Commit (Soft Reset)", "undo-commit"),
                    '42': ("🧹 Purge File from Git History", "purge-file"),
                    '43': ("✂️  Purge Sensitive String from History", "purge-string"),
                    '44': ("📝 Interactive History Editor (Edit/Delete Commits)", "edit-history"),
                    '45': ("📖 Remediation Help & Guide", "remediation-help"),
                    '46': ("🛡️  Install Pre-Commit Security Hook", "install-hook"),
                    '47': ("🗑️  Uninstall Pre-Commit Security Hook", "uninstall-hook"),
                    '48': ("🛡️  Scan & Remediate Secrets (Auto-Workflow)", "remediate-secrets"),
                    'M': ("📘 View Full User Manual", "manual"),
                    'H': ("❓ Show Help for Feature", "help"),
                    '0': ("Exit PyGitUp", "exit")
                }

                display_menu(menu_options)
                max_choice = max([int(k) for k in menu_options.keys() if k.isdigit()])
                choice = input(f"\n👉 Enter your choice (0-{max_choice}): ")
                
                if choice == '0':
                    print_info("Goodbye! 🚀")
                    break

                selected_option = menu_options.get(choice)
                if not selected_option:
                    print_error("Invalid choice. Try again.")
                    continue
                mode = selected_option[1]

            # Decrypt secrets only for modes that actually use them. A
            # non-interactive security hook has no TTY for a vault prompt and
            # does not use AI, so it stays on the raw config.
            if mode in SECRET_MODES and not (non_interactive and mode == "security-scan"):
                config = load_config(args.config, decrypt=True)
                github_username = get_github_username(config)
                github_token = get_github_token(config)

            # Credential setup is required only for GitHub-backed modes.
            if mode in GITHUB_MODES:
                config, github_username, github_token = ensure_github_credentials(config, args, mode)
                if not github_username or not github_token:
                    print_error("GitHub credentials are required for this mode.")
                    if not is_interactive:
                        return
                    continue
                # Seed local expiry tracking; the /user endpoint does not expose
                # fine-grained token expiry, so unregistered tokens are always
                # reported as non-expiring.
                from .utils.token_manager import get_token_tracker
                from .utils.token_manager import generate_token_fingerprint
                tracker = get_token_tracker()
                if generate_token_fingerprint(github_token) not in tracker.tracking_data:
                    tracker.register_token(github_token, github_username, "Registered on first use")
                if not offline_queue_done and mode != "process-queue":
                    process_offline_queue(github_username, github_token, config)
                    offline_queue_done = True

            # Structured agent surface: --json for supported read-only modes.
            if getattr(args, "json", False):
                from .agent import json_api
                from .agent.exit_codes import EXIT_AUTH, EXIT_OK, EXIT_POLICY, EXIT_USER_ERROR

                if mode in json_api.JSON_MODES:
                    import contextlib
                    with contextlib.redirect_stdout(sys.stderr):
                        payload = json_api.dispatch(mode, args)
                    json_api.emit(payload)
                    if payload.get("status") == 401:
                        code = EXIT_AUTH
                    elif payload.get("policy"):
                        code = EXIT_POLICY
                    else:
                        code = EXIT_OK if payload.get("ok") else EXIT_USER_ERROR
                    if not is_interactive:
                        sys.exit(code)
                    continue
                json_api.emit({"ok": False, "error": f"Mode '{mode}' does not support --json."})
                if not is_interactive:
                    sys.exit(EXIT_USER_ERROR)
                continue

            # Execute the corresponding function based on the mode
            if mode == "agent-eval":
                from .agent import json_api
                from .agent.evals import run_evals
                from .agent.exit_codes import EXIT_OK, EXIT_USER_ERROR

                import contextlib
                with contextlib.redirect_stdout(sys.stderr):
                    result = run_evals()
                json_api.emit(result)
                if not is_interactive:
                    sys.exit(EXIT_OK if result["ok"] else EXIT_USER_ERROR)
            elif mode == "mcp-server":
                from .agent.mcp_server import run_server

                run_server()
            elif mode == "manual":
                show_manual()
            elif mode == "help":
                show_help_for_mode("")
            elif mode == "project":
                upload_project_directory(github_username, github_token, config, args)
            elif mode == "file":
                upload_single_file(github_username, github_token, config, args)
            elif mode == "batch":
                upload_batch_files(github_username, github_token, config, args)
            elif mode == "template":
                create_project_from_template(github_username, github_token, config, args)
            elif mode == "release":
                create_release_tag(github_username, github_token, config, args)
            elif mode == "multi-repo":
                update_multiple_repos(github_username, github_token, config, args)
            elif mode == "scan-todos":
                scan_todos(github_username, github_token, config, args)
            elif mode == "offline-queue":
                queue_offline_commit(config, args)
            elif mode == "process-queue":
                process_offline_queue(github_username, github_token, config, args)
            elif mode == "request-review":
                request_code_review(github_username, github_token, config, args)
            elif mode == "smart-push":
                smart_push(github_username, github_token, config, args)
            elif mode == "generate-docs":
                generate_documentation(github_username, github_token, config, args)
            elif mode == "analytics":
                generate_analytics(github_username, github_token, config, args)
            elif mode == "configure":
                configuration_wizard()
                config = load_config(args.config)
                github_username = get_github_username(config)
                github_token = get_github_token(config)
            elif mode == "branch":
                manage_branches(args)
            elif mode == "stash":
                manage_stashes(args)
            elif mode == "tag":
                manage_tags(args)
            elif mode == "cherry-pick":
                cherry_pick_commit(args)
            elif mode == "gist":
                manage_gists(args, github_username, github_token)
            elif mode == "webhook":
                manage_webhooks(args, github_username, github_token)
            elif mode == "actions":
                manage_actions(args, github_username, github_token, config)
            elif mode == "pr":
                manage_pull_requests(args, github_username, github_token)
            elif mode == "audit":
                repo_to_audit = args.repo if args and hasattr(args, 'repo') and args.repo else input("Enter repo name for GitHub security scan: ")
                run_audit(github_username, repo_to_audit, github_token)
            elif mode == "visibility":
                manage_repo_visibility(args, github_username, github_token)
            elif mode == "repo-info":
                get_detailed_repo_info(args, github_token)
            elif mode == "delete-repo":
                delete_repository(args, github_username, github_token)
            elif mode == "bulk-mgmt":
                manage_bulk_repositories(github_token)
            elif mode == "migrate":
                migrate_repository(github_username, github_token, config, args)
            elif mode == "fork-intel":
                url = args.url if args and hasattr(args, 'url') and args.url else input("Enter repository URL: ")
                owner, repo_name = parse_github_url(url)
                if owner and repo_name:
                    get_fork_intelligence(owner, repo_name, github_token)
                else:
                    print_error("Invalid repository URL.")
            elif mode == "ai-commit":
                ai_commit_workflow(github_username, github_token, config)
            elif mode == "ai-diagnostic":
                ai_key = config["github"].get("ai_api_key")
                list_available_ai_models(ai_key)
            elif mode == "ssh-setup":
                setup_ssh_infrastructure(config, github_token)
            elif mode == "tui":
                run_tui()
            elif mode == "accounts":
                print_header("Account & Profile Manager")
                profiles = list_profiles()
                active_path = get_active_profile_path()
                active_name = os.path.basename(active_path).replace(".yaml", "")
                console.print(f"Current Active Profile: [bold green]{active_name}[/bold green]")
                print("\nAvailable Profiles:")
                for p in profiles:
                    marker = "➜ " if p == active_name else "  "
                    print(f"{marker}{p}")
                print("\n[bold]Options:[/bold]")
                print("1: Switch Profile")
                print("2: Add New Account")
                print("3: Force Update Token (if old token is revoked)")
                print("4: Back")
                acc_choice = input("\n👉 Choice: ")
                if acc_choice == '1':
                    target = input("Enter profile name to switch to: ")
                    success, msg = set_active_profile(target)
                    if success:
                        print_success(msg)
                        config = load_config(args.config)
                        github_username = get_github_username(config)
                        github_token = get_github_token(config)
                    else:
                        print_error(msg)
                elif acc_choice == '2':
                    configuration_wizard()
                    config = load_config(args.config)
                    github_username = get_github_username(config)
                    github_token = get_github_token(config)
                elif acc_choice == '3':
                    print_info("\nForce Token Update - Use when old token is revoked")
                    import getpass
                    new_token = getpass.getpass("Enter your new GitHub token (hidden): ").strip()
                    if new_token:
                        from .utils.token_manager import force_update_token
                        updated, message = force_update_token(new_token, github_username)
                        if updated:
                            print_success(message)
                            print_info("Restarting PyGitUp...")
                            os.execl(sys.executable, sys.executable, *sys.argv)
                        else:
                            print_error(message)
                    else:
                        print_error("No token provided.")
                elif acc_choice == '4':
                    pass  # Back to menu
            # === SECURITY FEATURES ===
            elif mode == "security-scan":
                print_info("🔒 Running Enhanced Security Scan...")
                
                # Check for non-interactive mode (for hooks/CI)
                is_non_interactive = os.environ.get("PYGITUP_NON_INTERACTIVE") == "1"
                
                # Prompt for AI enhancement
                use_ai = False
                ai_key = config["github"].get("ai_api_key")
                
                if not is_non_interactive:
                    if not ai_key:
                        print_info("\n🤖 AI Enhancement Available")
                        print("AI can provide:")
                        print("  • Smarter vulnerability analysis")
                        print("  • Reduced false positives")
                        print("  • Custom remediation code")
                        print("\n⚠️  Requires Gemini API key")
                        
                        choice = input("\nWould you like to configure AI now? (y/n): ").strip().lower()
                        if choice in ['y', 'yes']:
                            print_info("\nTo get a Gemini API key:")
                            print("  1. Visit: https://makersuite.google.com/app/apikey")
                            print("  2. Copy your API key")
                            print("  3. Run Option 14 (Configure) to add it")
                            print("\nContinuing with rule-based scan only...")
                    else:
                        ai_choice = input("\n🤖 Use AI to enhance findings? (y/n): ").strip().lower()
                        use_ai = ai_choice in ['y', 'yes']
                
                scan_path = getattr(args, "path", None) or "."
                findings = run_comprehensive_security_scan(scan_path, use_ai=use_ai, config=config)
                
                if findings:
                    report = get_security_report(findings)
                    print("\n" + report)
                    # Log the scan
                    AUDIT_LOGGER.log_event(
                        AuditEventType.SECURITY_SCAN,
                        user=github_username,
                        details={
                            "findings_count": len(findings),
                            "critical_count": len([f for f in findings if f.severity == 'critical']),
                            "ai_enhanced": use_ai
                        },
                        severity="high" if any(f.severity == 'critical' for f in findings) else "info"
                    )
                    
                    # Technical Exit for hooks
                    if is_non_interactive:
                        critical_findings = [f for f in findings if f.severity in ['critical', 'high']]
                        if critical_findings:
                            print_error(f"\n[bold red]FAILURE:[/bold red] Found {len(critical_findings)} critical/high vulnerabilities.")
                            sys.exit(1)
            elif mode == "token-health":
                print_info("🔐 Checking Token Health...")
                if github_token:
                    display_token_health_report(github_token, github_username)
                else:
                    print_error("No GitHub token found. Please configure your credentials.")
            elif mode == "supply-chain":
                print_info("📦 Running Supply Chain Security Scan...")
                run_supply_chain_scan(output_sbom=False)
            elif mode == "generate-sbom":
                print_info("📄 Generating Software Bill of Materials...")
                sbom_format = getattr(args, "sbom_format", None)
                if not sbom_format:
                    if non_interactive or not getattr(sys.stdin, "isatty", lambda: False)():
                        sbom_format = "spdx"
                    else:
                        print("\nSelect format:")
                        print("1: SPDX (JSON)")
                        print("2: CycloneDX (JSON)")
                        print("3: Both")
                        choice_value = input("\n👉 Choice [1]: ") or "1"
                        sbom_format = {"1": "spdx", "2": "cyclonedx", "3": "both"}.get(choice_value, "spdx")
                sbom_choice = {"spdx": "1", "cyclonedx": "2", "both": "3"}[sbom_format]
                
                # Get current directory
                current_dir = os.getcwd()
                print_info(f"   Scanning project: {current_dir}")

                if sbom_choice in ['1', '3']:
                    generate_sbom_spdx("sbom.spdx.json", directory=current_dir)
                if sbom_choice in ['2', '3']:
                    generate_sbom_cyclonedx("sbom.cyclonedx.json", directory=current_dir)
            elif mode == "rotate-token":
                from .utils.token_manager import get_rotation_manager
                manager = get_rotation_manager()
                if github_token:
                    manager.rotate_token(github_token, github_username)
                else:
                    print_error("No current token found to rotate.")
            elif mode == "issue-triage":
                list_and_triage_issues(github_username, github_token, config, args)
            elif mode == "undo-commit":
                from .utils.remediation import undo_last_commit
                undo_last_commit()
            elif mode == "purge-file":
                from .utils.remediation import purge_file_from_history
                file_to_purge = args.file if args and args.file else input("Enter filename to purge from history: ")
                purge_file_from_history(file_to_purge)
            elif mode == "purge-string":
                from .utils.remediation import purge_string_from_history
                secret_str = args.string if args and args.string else input("Enter exact string to redact from history: ")
                purge_string_from_history(secret_str)
            elif mode == "edit-history":
                from .utils.remediation import interactive_commit_manager
                interactive_commit_manager()
            elif mode == "remediation-help":
                from .utils.remediation import show_remediation_help
                show_remediation_help()
            elif mode == "install-hook":
                install_pre_commit_hook()
            elif mode == "uninstall-hook":
                uninstall_pre_commit_hook()
            elif mode == "remediate-secrets":
                from .utils.remediation import remediate_secrets_workflow
                remediate_secrets_workflow(config)
            elif mode == "manual":
                print_header("PyGitUp User Manual")
                # Try multiple paths to find the manual
                manual_paths = [
                    os.path.join(os.path.dirname(os.path.dirname(__file__)), "USER_MANUAL.md"),
                    os.path.join(os.getcwd(), "USER_MANUAL.md"),
                    "USER_MANUAL.md"
                ]
                manual_found = False
                for manual_path in manual_paths:
                    if os.path.exists(manual_path):
                        manual_found = True
                        print_success(f"Manual found at: {manual_path}")
                        print("\n📘 Full manual available at: USER_MANUAL.md")
                        print("\nQuick Reference:")
                        print("  • Core: Options 1-4 (Upload/Create)")
                        print("  • Git: Options 15-18 (Branch/Stash/Tag)")
                        print("  • GitHub: Options 19-22, 24-29")
                        print("  • Security: Options 23, 35-39, 41-45")
                        print("  • AI: Options 30-32, 40")
                        print("\n💡 Tip: Use Option H for feature-specific help")
                        print("📖 Full manual: USER_MANUAL.md")
                        print("\nTo view the manual:")
                        print(f"  cat {manual_path}")
                        break
                
                if not manual_found:
                    print_error("Manual file not found in current directory")
                    print_info("See: https://github.com/frederickabrah/PyGitUp/wiki")
            elif mode == "help":
                # Show help for a specific feature
                print_header("Feature Help")
                print("Enter the feature number or name to get help (or 'list' to see all):")
                help_choice = input("\n👉 Choice: ").strip().lower()
                
                if help_choice == "list":
                    print("\nAvailable Features:")
                    for mode_name, description in sorted(HELP_TEXTS.items()):
                        print(f"  • {mode_name}: {description[:60]}...")
                elif help_choice in HELP_TEXTS:
                    show_help_for_mode(help_choice)
                else:
                    # Try to match by menu number
                    menu_map = {
                        '1': 'project', '2': 'file', '3': 'batch', '4': 'template',
                        '5': 'release', '6': 'multi-repo', '7': 'scan-todos',
                        '8': 'offline-queue', '9': 'process-queue', '10': 'request-review',
                        '11': 'smart-push', '12': 'generate-docs', '13': 'analytics',
                        '14': 'configure', '15': 'branch', '16': 'stash', '17': 'tag',
                        '18': 'cherry-pick', '19': 'gist', '20': 'webhook', '21': 'actions',
                        '22': 'pr', '23': 'audit', '24': 'visibility', '25': 'repo-info',
                        '26': 'delete-repo', '27': 'bulk-mgmt', '28': 'migrate',
                        '29': 'fork-intel', '30': 'ai-commit', '31': 'accounts',
                        '32': 'ai-diagnostic', '33': 'ssh-setup', '34': 'tui',
                        '35': 'security-scan', '36': 'token-health', '37': 'supply-chain',
                        '38': 'generate-sbom', '39': 'rotate-token', '40': 'issue-triage',
                        '41': 'undo-commit', '42': 'purge-file', '43': 'purge-string',
                        '44': 'edit-history', '45': 'remediation-help'
                    }
                    if help_choice in menu_map:
                        show_help_for_mode(menu_map[help_choice])
                    else:
                        print_warning(f"Unknown feature: {help_choice}")
                        print("Type 'list' to see all available features.")
            # === END SECURITY FEATURES ===
            else:
                print_error("Invalid mode selected.")
                if not is_interactive: sys.exit(1)

            print_success("Operation complete.")
            if not is_interactive:
                break
            input("\n⌨️  Press Enter to return to the menu...")
            import subprocess as _sp
            try:
                _sp.run(["cls"] if os.name == 'nt' else ["clear"], check=False)
            except Exception:
                pass
            show_banner()

    except KeyboardInterrupt:
        print("\n")
        print_info("PyGitUp interrupted by user. Exiting...")
        sys.exit(0)
    except Exception as e:
        from .agent.exit_codes import CODE_NAMES, exit_code_for_exception

        code = exit_code_for_exception(e)
        if os.environ.get("PYGITUP_DEBUG"):
            import traceback
            traceback.print_exc()
        print_error(f"A critical error occurred ({CODE_NAMES[code]}): {e}")
        print_info("Set PYGITUP_DEBUG=1 for a full traceback, or report at: https://github.com/frederickabrah/PyGitUp/issues")
        sys.exit(code)

if __name__ == "__main__":
    main()