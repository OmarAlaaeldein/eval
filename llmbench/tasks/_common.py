"""Helpers shared by the built-in tasks."""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "data"
SANDBOX = ("docker", str(Path(__file__).resolve().parent / "sandbox" / "compose.yaml"))


def extract_code(text: str) -> str:
    """Take the last fenced code block if there is one, otherwise the whole reply."""
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    return (blocks[-1] if blocks else text).strip() + "\n"
