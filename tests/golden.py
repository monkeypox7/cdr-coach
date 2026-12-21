"""Golden run: one synthetic client through the whole Phase 1 run, then a score you can compare run to run.

    python tests/golden.py          offline (mock): free, checks the pipeline only
    python tests/golden.py --live   real Gemini from .env: spends a few cents, this is the real quality check

Change a prompt or a model in .env, run --live again and read the "was" numbers: fewer MISSING, flagged and invented,
and fewer tokens, is better. Synthetic client only (CLAUDE.md): never put a real client's documents here.
"""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "app"))

from core import db, draft, extract, llm, pipeline, projects, rules  # noqa: E402

LAST = HERE / "golden_last.json"  # {"mock": score, "live": score}: the previous run of each mode, for "was"
_FACTS = ("Location: Sample Institute of Technology, City\nRole: Student designer\nSolo or team: solo\n"
          "Organisation: Sample Institute of Technology\nTools and software: CAD software; analysis software\n")
PROJECTS = {  # on top of the demo client's own files; "Field: value" lines also feed the offline mock
    "pump_impeller.txt": "Title: Design of a centrifugal pump impeller\nDuration: Jan 2019 - Jun 2019\n" + _FACTS
    + "Parameters: flow rate 12 L/s; head 20 m; speed 1450 rpm\n"
      "Steps: Sized the impeller from the duty point; Modelled it in CAD; Ran a flow check\n"
      "Results: Efficiency of 72 percent at the design point\nProblems: Backflow at the inlet\n"
      "Standards: IS 5120; ISO 9906\n",
    "shaft_design.txt": "Title: Design of a gearbox shaft\nDuration: Jul 2019 - Nov 2019\n" + _FACTS
    + "Parameters: power 15 kW; speed 900 rpm\nSteps: Calculated the loads; Chose the diameter; Checked fatigue\n"
      "Results: Safety factor of 2.4 in fatigue\nProblems: Keyway stress was too high\n"
      "Standards: IS 2693; ISO 286-1\n",
}


def run():
    """Uses the DB and mode the caller already set up. -> score dict (every value a number)."""
    db.init_db()
    cid = extract.create_demo_case()
    fixtures = {**PROJECTS, "test_rig.txt": "Title: Test rig verification\n" + _FACTS
                + "Steps: Set up the test rig; Verified the sensor range\nResults: The test rig passed its checks\n"}
    chosen = {}
    for n, (name, text) in enumerate(fixtures.items(), 1):
        f = db.add_file(cid, "project", name, text.encode(), "text/plain")
        title = text.splitlines()[0].split(": ", 1)[1]
        chosen[n] = projects.add_manual_candidate(cid, title, "Synthetic test project", "Synthetic own report",
                                                   "own_file", file_id=f["id"])["id"]
    projects.assign(cid, chosen)
    res = pipeline.generate_all(cid, "", "Golden Test")
    s = dict.fromkeys(("drafted", "words", "counted", "missing", "errors", "invented", "flagged", "critical", "high", "low"), 0)
    for n, r in res.items():
        if not r["ok"]:
            continue
        s["drafted"] += 1
        s["words"] += sum(rules.count_words(t) for t in r["sections"].values())
        s["counted"] += sum(rules.prose_words(r["sections"][k]) for k in rules.COUNTED)  # the G3 total, 3 CEs
        s["missing"] += sum(len(re.findall(r"\[MISSING", t)) for t in r["sections"].values())
        s["errors"] += sum(1 for x in r["findings"] if x["severity"] == "error" and x["rule_id"] != "M1")
        s["invented"] += sum(1 for x in r["findings"] if x["rule_id"] in ("D-NUM", "D-STD", "D-TOOL", "D-EXP", "D-CLAIM", "D-CALC", "D-CITE"))
        flags = draft.review_flags(cid, n)
        s["flagged"] += len(flags)  # sections to review; critical, high and low count the single flags
        for f in (x for v in flags.values() for x in v):
            s[f["level"]] += 1
    rows = db.usage_summary(cid)
    tier = {m: t for t, m in llm.models().items()}
    s.update(calls=sum(r["calls"] for r in rows), tokens_in=sum(r["in_t"] or 0 for r in rows),
             tokens_cached=sum(r["cached_t"] or 0 for r in rows), tokens_out=sum(r["out_t"] or 0 for r in rows),
             usd=round(sum(llm._cost(tier[r["model"]], r["in_t"], r["out_t"]) or 0 for r in rows
                           if r["model"] in tier), 4))
    return s


def main():
    live = "--live" in sys.argv
    os.environ["LLM_MOCK"] = "" if live else "1"
    if live and not llm.is_live():
        sys.exit("No GEMINI_API_KEY in .env: cannot run --live.")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:  # Windows keeps app.db open until exit
        db.DATA, db.DB_PATH = Path(d), Path(d) / "app.db"
        s = run()
    mode = "live" if live else "mock"
    saved = json.loads(LAST.read_text()) if LAST.exists() else {}
    was = saved.get(mode, {})
    print(f"Golden run ({mode}): {s['drafted']} of 3 Career Episodes drafted")
    for k, v in s.items():
        print(f"  {k:14}{v:>10}" + (f"   (was {was[k]})" if k in was else ""))
    LAST.write_text(json.dumps({**saved, mode: s}))


if __name__ == "__main__":
    main()
