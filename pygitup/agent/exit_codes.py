"""Stable process exit codes for CLI and agent callers."""

EXIT_OK = 0
EXIT_USER_ERROR = 1
EXIT_AUTH = 2
EXIT_POLICY = 3
EXIT_NETWORK = 4
EXIT_INTERNAL = 5

CODE_NAMES = {
    EXIT_OK: "ok",
    EXIT_USER_ERROR: "user_error",
    EXIT_AUTH: "auth",
    EXIT_POLICY: "policy",
    EXIT_NETWORK: "network",
    EXIT_INTERNAL: "internal",
}


def exit_code_for_exception(exc):
    """Map an exception to a stable exit code and machine-readable name."""
    name = type(exc).__name__.lower()
    message = str(exc).lower()
    if any(word in name or word in message for word in ("auth", "permission", "credential")):
        return EXIT_AUTH
    if any(word in name or word in message for word in ("policy", "safety", "confirm")):
        return EXIT_POLICY
    if any(word in name or word in message for word in ("timeout", "connection", "network")):
        return EXIT_NETWORK
    if isinstance(exc, (ValueError, TypeError, KeyError)):
        return EXIT_USER_ERROR
    return EXIT_INTERNAL
