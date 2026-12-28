import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATEGORIES = ("work", "personal", "both")
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


def valid_name(name: str) -> bool:
    return len(name) <= 64 and NAME.fullmatch(name) is not None
