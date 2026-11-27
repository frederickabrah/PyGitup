"""
PyGitUp Automation Module
==========================
AI-powered automation features for GitHub workflows.

Only modules that actually ship with the package are imported here. Earlier
releases advertised several automation modules that were never present, which
made `import pygitup.automation` fail outright.
"""

from .release_notes import generate_ai_release_notes, generate_release_notes_from_commits
from .issue_triage import ai_label_issues, ai_prioritize_issues, auto_label_and_triage

__all__ = [
    'generate_ai_release_notes',
    'generate_release_notes_from_commits',
    'ai_label_issues',
    'ai_prioritize_issues',
    'auto_label_and_triage',
]
