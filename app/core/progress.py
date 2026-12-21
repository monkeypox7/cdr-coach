"""Live build progress. One JSON file per task in progress/. Stdlib only, safe to run as a script.

  python app/core/progress.py set TASK_ID STATUS "note" [--title T] [--owner O]
STATUS: todo | doing | done | blocked
"""
import argparse
import json
import os
import time
from pathlib import Path

DIR = Path(__file__).resolve().parents[2] / "progress"
STATUSES = ("todo", "doing", "done", "blocked")


def set_task(task_id, status, note="", title=None, owner=None, order=None):
    assert status in STATUSES, status
    DIR.mkdir(exist_ok=True)
    p = DIR / f"{task_id}.json"
    cur = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    cur.update({"id": task_id, "status": status, "updated": time.strftime("%H:%M:%S")})
    if note:
        cur["note"] = note
    if title:
        cur["title"] = title
    if owner:
        cur["owner"] = owner
    if order is not None:
        cur["order"] = order
    cur.setdefault("title", task_id)
    cur.setdefault("order", 99)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(cur, ensure_ascii=True), encoding="utf-8")
    os.replace(tmp, p)


def all_tasks():
    out = []
    for p in DIR.glob("*.json"):
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            pass
    return sorted(out, key=lambda t: (t.get("order", 99), t["id"]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["set"])
    ap.add_argument("task_id")
    ap.add_argument("status")
    ap.add_argument("note", nargs="?", default="")
    ap.add_argument("--title")
    ap.add_argument("--owner")
    a = ap.parse_args()
    set_task(a.task_id, a.status, a.note, a.title, a.owner)
    print("ok", a.task_id, a.status)
