"""Read the experiment-API status. The token never leaves this process."""

from __future__ import annotations

import sys
import time

from decaos.paths import ROOT

TOKEN_FILE = ROOT / "YOUR_TOKEN.txt"
_cache = {"at": 0.0, "value": None}


def account() -> dict:
    now = time.time()
    if _cache["value"] is not None and now - _cache["at"] < 60:
        return _cache["value"]
    value = _read()
    _cache["at"] = now
    _cache["value"] = value
    return value


def _read() -> dict:
    if not TOKEN_FILE.is_file():
        return {
            "connected": False,
            "note": "YOUR_TOKEN.txt is not on this machine. The log on disk is the record.",
        }
    try:
        tools = str(ROOT / "tools")
        if tools not in sys.path:
            sys.path.insert(0, tools)
        from deca_client import Deca

        status = Deca.from_token_file(str(TOKEN_FILE)).status()
    except Exception:
        return {
            "connected": False,
            "note": "YOUR_TOKEN.txt is here, and the experiment API did not answer. Nothing was submitted.",
        }
    budget = status.get("budget") or {}
    lab = budget.get("lab") or {}
    pilot = budget.get("pilot") or {}
    window = status.get("window") or {}
    return {
        "connected": True,
        "candidate_id": status.get("candidate_id"),
        "lab": {
            "used": lab.get("used"),
            "total": lab.get("total"),
            "remaining": lab.get("remaining"),
        },
        "pilot": {
            "used": pilot.get("used"),
            "total": pilot.get("total"),
            "remaining": pilot.get("remaining"),
        },
        "window_close": _when(window.get("close")),
        "note": "Read with the token in YOUR_TOKEN.txt. The token is not in this response, and this call does not submit a run.",
    }


def _when(value):
    if not value or "T" not in str(value):
        return value or "—"
    date, clock = str(value).split("T", 1)
    year, month, day = date.split("-")
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    hour = clock[:5]
    return f"{int(day)} {months[int(month) - 1]} {year}, {hour} Paris"
