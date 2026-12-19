"""Regenerate the task table in README.md from config/tasks.yaml."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from llmbench.config import load_tasks  # noqa: E402
from llmbench.report import task_table  # noqa: E402

START, END = "<!-- tasks:start -->", "<!-- tasks:end -->"
readme = ROOT / "README.md"
text = readme.read_text()
before, rest = text.split(START)
_, after = rest.split(END)
readme.write_text(f"{before}{START}\n{task_table(load_tasks()).strip()}\n{END}{after}")
print("README task table updated")
