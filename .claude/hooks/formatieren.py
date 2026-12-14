"""PostToolUse hook for Edit|Write: format and lint the changed Python file with ruff.

Exit code 2 sends the remaining ruff findings on stderr back to Claude to fix.
Exit code 0 means the file is clean or is not a Python file.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

EXIT_CLEAN = 0
EXIT_FINDINGS = 2

PROJECT_DIR = Path(os.environ.get("CLAUDE_PROJECT_DIR", Path(__file__).resolve().parents[2]))
RUFF = PROJECT_DIR / ".venv" / "bin" / "ruff"


def read_file_path() -> Path | None:
    try:
        file_path = json.load(sys.stdin).get("tool_input", {}).get("file_path", "")
    except (json.JSONDecodeError, AttributeError):
        return None
    return Path(file_path) if file_path else None


def run_ruff(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(RUFF), *args], cwd=PROJECT_DIR, capture_output=True, text=True, check=False
    )


def main() -> int:
    file_path = read_file_path()
    if file_path is None or file_path.suffix != ".py" or not file_path.exists():
        return EXIT_CLEAN
    run_ruff("format", str(file_path))
    result = run_ruff("check", "--fix", "--no-cache", "--output-format", "concise", str(file_path))
    if result.returncode != 0:
        print(f"Unfixable ruff findings in {file_path}:", file=sys.stderr)
        print(result.stdout.strip() or result.stderr.strip(), file=sys.stderr)
        return EXIT_FINDINGS
    return EXIT_CLEAN


if __name__ == "__main__":
    sys.exit(main())
