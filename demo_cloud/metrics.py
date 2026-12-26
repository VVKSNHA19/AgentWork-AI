"""Read committed evaluation artifacts; never fabricate absent metrics."""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]



def read_text_safe(path):
    raw = path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig")


def read_evaluation(root=ROOT):
    path = root / "final_evaluation_results.txt"
    try:
        data = json.loads(read_text_safe(path))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def read_tests(root=ROOT):
    try:
        text = read_text_safe(root / "final_test_results.txt")
    except OSError:
        return {}
    return {k: int(m.group(1)) for k in ("passed", "failed", "skipped")
            if (m := re.search(rf"\b(\d+) {k}\b", text))}


def pct(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 1:
        return f"{value:.1%}"
    return "—"


def count(value):
    return str(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else "—"
