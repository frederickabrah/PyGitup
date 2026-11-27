import subprocess
from ..utils.ui import print_success, print_error, print_info, print_header, print_warning

def smart_push(github_username, github_token, config, args=None):
    """Smart push that squashes meaningless commits with styled output."""
    if args and args.dry_run:
        print_info("*** Dry Run Mode: No changes will be made. ***")
        print_info("Would perform a smart push with commit squashing.")
        return

    if args and args.repo:
        repo_name = args.repo
    else:
        repo_name = input("Enter repository name: ")

    # Get squash patterns
    if args and args.squash_pattern:
        patterns = args.squash_pattern.split(",")
    else:
        patterns_input = input("Enter commit message patterns to squash (comma-separated) [typo,fix,update,WIP]: ")
        patterns = patterns_input.split(",") if patterns_input else ["typo", "fix", "update", "WIP"]

    print_info(f"Smart pushing to {repo_name} with squash patterns: {patterns}")

    try:
        # Get the last 10 commits
        log_result = subprocess.run(["git", "log", "--oneline", "-n", "10"], capture_output=True, text=True, check=True)
        commits = log_result.stdout.strip().split("\n")

        # Identify commits to squash
        commits_to_squash = []
        for commit in commits:
            parts = commit.split(" ", 1)
            if len(parts) < 2: continue
            commit_hash, commit_message = parts
            for pattern in patterns:
                if pattern.lower() in commit_message.lower():
                    commits_to_squash.append(commit_hash)
                    break

        if not commits_to_squash:
            print_info("No commits to squash. Pushing normally.")
            subprocess.run(["git", "push"], check=True)
            print_success("Pushed to GitHub.")
            return

        print_info(f"Found {len(commits_to_squash)} commits to squash: {commits_to_squash}")

        # The parent of the oldest commit to be squashed
        squash_base = f"{commits_to_squash[-1]}~"

        # Get the messages of the commits being squashed for the new commit message
        squashed_messages = []
        for commit_hash in reversed(commits_to_squash):
            msg = subprocess.run(["git", "log", "--format=%B", "-n", "1", commit_hash], capture_output=True, text=True, check=True).stdout.strip()
            squashed_messages.append(msg)

        new_commit_message = f"Squashed {len(squashed_messages)} commits\n\n" + "\n".join(f"- {msg}" for msg in squashed_messages)

        print_warning("⚠️  FORCE PUSH WARNING:")
        print_warning("  This will OVERWRITE remote history!")
        print_warning("  All collaborators must re-clone!")
        confirm = input("\nType 'YES' to confirm force push: ").strip()
        if confirm != 'YES':
            print_info("Force push cancelled. Pushing normally...")
            subprocess.run(["git", "push"], check=True)
            print_success("Pushed to GitHub.")
            return

        import re
        if not re.match(r'^[0-9a-fA-F]{4,40}~?$', squash_base):
            print_error("Invalid squash base.")
            return
        print_info(f"Resetting to {squash_base} and preparing to squash.")
        subprocess.run(["git", "reset", "--soft", "--", squash_base] if squash_base.startswith("-") else ["git", "reset", "--soft", squash_base], check=True)

        print_info("Creating new squashed commit.")
        subprocess.run(["git", "commit", "-m", new_commit_message], check=True)

        print_warning("Force-pushing the new history. This will overwrite the remote history.")
        subprocess.run(["git", "push", "--force-with-lease"], check=True)

        print_success("Smart push complete.")

    except subprocess.CalledProcessError as e:
        print_error(f"Git command failed: {e}")
    except Exception as e:
        print_error(f"An unexpected error occurred: {e}")