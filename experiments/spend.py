#!/usr/bin/env python3
"""Spend the lab and pilot budget. Separate from run.py so a rebuild cannot spend twice.

Reads YOUR_TOKEN.txt, posts the plan in experiments/plan.json, and writes experiments/log.json.
Pilots are submitted first because they take about 90 minutes.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from deca_client import Deca  # noqa: E402
from decaos.paths import EXPERIMENTS  # noqa: E402

TOKEN = ROOT / "YOUR_TOKEN.txt"
LOG = EXPERIMENTS / "log.json"
PLAN = EXPERIMENTS / "plan.json"


def _history_items(payload):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("experiments", "history", "items", "results"):
            if isinstance(payload.get(key), list):
                return payload[key]
    return []


def _load_log():
    if LOG.exists():
        return json.loads(LOG.read_text(encoding="utf-8"))
    return {"runs": []}


def _save(log):
    EXPERIMENTS.mkdir(exist_ok=True)
    LOG.write_text(json.dumps(log, indent=2) + "\n", encoding="utf-8")


def _already(log, title):
    return any(row.get("title") == title for row in log["runs"])


def main():
    if not PLAN.exists():
        sys.exit("No experiments/plan.json. Run python run.py first.")
    if not TOKEN.exists():
        sys.exit("YOUR_TOKEN.txt is missing.")
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    api = Deca.from_token_file(str(TOKEN))
    status = api.status()
    print("budget", {k: status.get(k) for k in status if "token" not in k.lower()})
    history = _history_items(api.history())
    log = _load_log()
    known_notes = {row.get("note") for row in log["runs"]}
    for item in history:
        note = item.get("note") or ""
        if note in known_notes:
            continue
        # Recover a run the log missed, matched on the note we send.
        log["runs"].append(
            {
                "id": item.get("id"),
                "scale": item.get("scale"),
                "title": note.split(".", 1)[0],
                "note": note,
                "conditions": (item.get("conditions") or item.get("request", {})).get("conditions", item.get("conditions")),
                "status": item.get("status"),
                "result": item.get("result"),
                "ready_at": item.get("ready_at"),
                "recovered_from_history": True,
            }
        )
        known_notes.add(note)
    _save(log)

    for row in log["runs"]:
        if row.get("status") == "done" or not row.get("id"):
            continue
        fresh = api.get(row["id"])
        row["status"] = fresh.get("status", row.get("status"))
        row["result"] = fresh.get("result")
        row["ready_at"] = fresh.get("ready_at", row.get("ready_at"))
        print("refresh", row.get("title"), row["status"])
    _save(log)

    ordered = sorted(plan["runs"], key=lambda r: 0 if r["scale"] == "pilot" else 1)
    for item in ordered:
        if _already(log, item["title"]):
            print("skip", item["title"])
            continue
        note = f"{item['title']}. {item['note']}"
        call = api.pilot if item["scale"] == "pilot" else api.lab
        print("submit", item["scale"], item["title"])
        response = call(item["conditions"], note=note)
        result = response.get("result") if isinstance(response, dict) else None
        log["runs"].append(
            {
                "id": response.get("id"),
                "scale": item["scale"],
                "title": item["title"],
                "note": note,
                "conditions": item["conditions"],
                "status": response.get("status"),
                "result": result,
                "ready_at": response.get("ready_at"),
                "budget_remaining": response.get("budget_remaining"),
            }
        )
        _save(log)
        if result:
            print(
                "  ",
                result.get("yield_pct"),
                result.get("impurity_pct"),
                "Tmax",
                result.get("T_max"),
                "Pd",
                result.get("pd_ppm"),
            )
        else:
            print("  ", response.get("status"), response.get("ready_at"))
    print("log", LOG)


if __name__ == "__main__":
    main()
