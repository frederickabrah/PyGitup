import re
import subprocess
import questionary
from ..utils.ui import print_success, print_error, print_info, print_header

def cherry_pick_commit(args):
    """Cherry-pick a commit with styled output."""
    commit_hash = args.commit_hash if hasattr(args, 'commit_hash') else None
    if not commit_hash:
        print_header("Cherry-Pick Commit")
        commit_hash = questionary.text("Enter the hash of the commit to cherry-pick").ask()

    if not commit_hash or not re.match(r'^[0-9a-fA-F]{4,40}$', commit_hash.strip()):
        print_error("Invalid commit hash. Must be 4-40 hex chars.")
        return
    commit_hash = commit_hash.strip()

    try:
        print_info(f"Cherry-picking commit: {commit_hash}")
        subprocess.run(["git", "cherry-pick", "--", commit_hash], check=True)
        print_success(f"Successfully cherry-picked {commit_hash}")
    except subprocess.CalledProcessError as e:
        print_error(f"Git command failed: {e}")
    except Exception as e:
        print_error(f"An unexpected error occurred: {e}")