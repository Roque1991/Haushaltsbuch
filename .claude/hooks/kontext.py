"""SessionStart hook: print the current git branch and the open tasks as context for Claude.

A task in docs/aufgaben/ is done when its latest review in docs/reviews/ reports
"kritisch: 0". Every other task is open; its stage shows how far it got.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(os.environ.get("CLAUDE_PROJECT_DIR", Path(__file__).resolve().parents[2]))
TASKS_DIR = PROJECT_DIR / "docs" / "aufgaben"
PLANS_DIR = PROJECT_DIR / "docs" / "plaene"
REVIEWS_DIR = PROJECT_DIR / "docs" / "reviews"
CRITICAL_COUNT = re.compile(r"kritisch:\s*(\d+)")


def current_branch() -> str:
    result = subprocess.run(
        ["git", "branch", "--show-current"],
        cwd=PROJECT_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() or "unknown (detached HEAD or no git repository)"


def latest_critical_count(review: Path) -> int | None:
    counts = CRITICAL_COUNT.findall(review.read_text(encoding="utf-8"))
    return int(counts[-1]) if counts else None


def task_stage(task_name: str) -> str | None:
    """Return the stage of an open task, or None if the task is done."""
    review = REVIEWS_DIR / f"{task_name}.md"
    if review.exists():
        critical = latest_critical_count(review)
        if critical == 0:
            return None
        return f"in review, {critical} critical finding(s)" if critical else "in review"
    if (PLANS_DIR / f"{task_name}.md").exists():
        return "planned, not reviewed yet"
    return "not started"


def open_tasks() -> list[tuple[str, str]]:
    if not TASKS_DIR.is_dir():
        return []
    tasks = []
    for task in sorted(TASKS_DIR.glob("*.md")):
        stage = task_stage(task.stem)
        if stage is not None:
            tasks.append((task.stem, stage))
    return tasks


def main() -> int:
    print(f"Current git branch: {current_branch()}")
    tasks = open_tasks()
    if not tasks:
        print("Open tasks in docs/aufgaben/: none")
        return 0
    print("Open tasks in docs/aufgaben/:")
    for name, stage in tasks:
        print(f"- {name}: open ({stage})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
