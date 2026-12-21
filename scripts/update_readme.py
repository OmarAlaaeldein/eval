"""Regenerate the task table in docs/tasks.md from config/tasks.yaml."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from llmbench.config import load_tasks  # noqa: E402
from llmbench.report import task_table  # noqa: E402

START, END = "<!-- tasks:start -->", "<!-- tasks:end -->"
readme = ROOT / "docs" / "tasks.md"
text = readme.read_text()
before, rest = text.split(START)
_, after = rest.split(END)
readme.write_text(f"{before}{START}\n{task_table(load_tasks(), link_base="../").strip()}\n{END}{after}")
print("docs/tasks.md task table updated")

import re  # noqa: E402

specs = load_tasks()
areas = len({s.area for s in specs})
top = ROOT / "README.md"
t = top.read_text()
t = re.sub(r"<!-- counts -->.*?<!-- /counts -->",
           f"<!-- counts -->**{len(specs)} tasks in {areas} areas**<!-- /counts -->", t, flags=re.S)
top.write_text(t)
print("README.md counts updated")
