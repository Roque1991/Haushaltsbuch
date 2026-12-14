"""PreToolUse hook for Edit|Write|Bash: block writes into a forbidden project directory.

Usage: pfad_sperre.py <directory relative to the project, e.g. tests/>

Edit/Write: file_path is usually absolute, so both paths are resolved and compared
relative to $CLAUDE_PROJECT_DIR.

Bash: a shell command cannot be resolved reliably, so the check is deliberately
conservative. A command is blocked if it mentions the forbidden directory and
contains anything that can write files (redirection, sed -i, rm, mv, git restore, ...).
Read-only commands such as `pytest tests/` or `cat tests/x.py` stay allowed.

Exit code 2 blocks the call and tells Claude why on stderr.
"""

import json
import os
import re
import sys
from pathlib import Path

EXIT_ALLOW = 0
EXIT_BLOCK = 2

PROJECT_DIR = Path(
    os.environ.get("CLAUDE_PROJECT_DIR", Path(__file__).resolve().parents[2])
).resolve()

WRITE_PATTERNS = [
    r"(?<![0-9&<>])>{1,2}(?!&)(?!\s*/dev/null)",
    r"\bsed\b[^|;&]*\s-[a-zA-Z]*i",
    r"\bperl\b[^|;&]*\s-[a-zA-Z]*i",
    r"\b(tee|rm|rmdir|mv|cp|touch|mkdir|truncate|ln|chmod|dd|install|patch|unzip|tar)\b",
    r"\bgit\s+(checkout|restore|rm|mv|apply|stash|reset|clean)\b",
    r"\b(open|write_text|write_bytes|unlink|rmtree|rename|replace)\s*\(",
]


def resolve_in_project(path: str) -> Path:
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = PROJECT_DIR / candidate
    return candidate.resolve()


def describe(directory: Path) -> str:
    return f"{directory.relative_to(PROJECT_DIR)}/"


def file_path_violation(file_path: str, forbidden_dir: Path) -> str | None:
    target = resolve_in_project(file_path)
    if target == forbidden_dir or target.is_relative_to(forbidden_dir):
        return f"{describe(forbidden_dir)} ({target.relative_to(PROJECT_DIR)})"
    return None


def mentions_directory(command: str, forbidden_dir: Path) -> bool:
    relative_name = re.escape(str(forbidden_dir.relative_to(PROJECT_DIR)))
    relative_mention = rf"(?<![\w.-])(\./)?{relative_name}(/|(?![\w.-]))"
    absolute_mention = re.escape(str(forbidden_dir))
    return bool(re.search(relative_mention, command) or re.search(absolute_mention, command))


def can_write(command: str) -> bool:
    return any(re.search(pattern, command) for pattern in WRITE_PATTERNS)


def command_violation(command: str, forbidden_dir: Path) -> str | None:
    if mentions_directory(command, forbidden_dir) and can_write(command):
        return f"{describe(forbidden_dir)} (shell command that may write there)"
    return None


def find_violation(tool_input: dict, forbidden_dir: Path) -> str | None:
    if "command" in tool_input:
        return command_violation(tool_input["command"] or "", forbidden_dir)
    if tool_input.get("file_path"):
        return file_path_violation(tool_input["file_path"], forbidden_dir)
    raise ValueError("hook input has neither file_path nor command")


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("Blocked: pfad_sperre.py needs exactly one forbidden directory.", file=sys.stderr)
        return EXIT_BLOCK
    forbidden_dir = resolve_in_project(argv[0])
    try:
        tool_input = json.load(sys.stdin).get("tool_input", {})
        violation = find_violation(tool_input, forbidden_dir)
    except (json.JSONDecodeError, AttributeError, ValueError) as error:
        print(f"Blocked: hook input could not be read ({error}).", file=sys.stderr)
        return EXIT_BLOCK
    if violation:
        print(
            f"Blocked: this agent must not write to {violation}. Report the needed change instead.",
            file=sys.stderr,
        )
        return EXIT_BLOCK
    return EXIT_ALLOW


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
