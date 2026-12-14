"""PreToolUse hook for Bash: block dangerous commands and tell Claude why.

Exit code 2 blocks the command; Claude Code passes stderr back to Claude.
Exit code 0 lets the command run.
"""

import json
import re
import sys

EXIT_ALLOW = 0
EXIT_BLOCK = 2

FORBIDDEN_PATTERNS = [
    (
        r"\bgit\s+push\b[^;&|\n]*\bmain\b",
        "pushing to main is not allowed; merge into main only via a pull request",
    ),
    (
        r"\bgit\s+push\b[^;&|\n]*(\s--force\b|\s--force-with-lease\b|\s-[a-zA-Z]*f\b)",
        "force push rewrites the history on GitHub",
    ),
    (
        r"\bgit\s+add\b.*\s(-A|--all|\.)(\s|$)",
        "add files one by one with 'git add <path>' so .claude/.env is never staged",
    ),
    (
        r"\bgit\s+commit\b.*(\s--all\b|\s-[a-zA-Z]*a[a-zA-Z]*\b)",
        "'git commit -a' stages everything; add files one by one with 'git add <path>'",
    ),
    (
        r"--no-verify\b",
        "git checks must not be skipped",
    ),
    (
        r"\brm\b(?=.*\s-[a-zA-Z]*[rR])(?=.*\s-[a-zA-Z]*f)",
        "recursive forced delete; delete specific files or ask the user",
    ),
]


def find_violation(command: str) -> str | None:
    for pattern, reason in FORBIDDEN_PATTERNS:
        if re.search(pattern, command):
            return reason
    return None


def main() -> int:
    try:
        command = json.load(sys.stdin).get("tool_input", {}).get("command", "")
    except (json.JSONDecodeError, AttributeError):
        print("Blocked: hook input could not be read.", file=sys.stderr)
        return EXIT_BLOCK
    reason = find_violation(command)
    if reason:
        print(f"Blocked: {reason}.", file=sys.stderr)
        return EXIT_BLOCK
    return EXIT_ALLOW


if __name__ == "__main__":
    sys.exit(main())
