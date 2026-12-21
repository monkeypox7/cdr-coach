"""Starter outlines and feedback for one CE section. The LLM sees only the client's Fact Sheet.

It never writes the section: the outline is a skeleton to rewrite, feedback is a list of suggestions.
"""
import json
import re

from . import db, llm, rules, templates

SYSTEM_OUTLINE = (
    "Use only the facts provided. If a fact is missing write [MISSING: what is needed]. "
    "Do not invent numbers, names, standards, results. Write in the voice the section needs "
    "(first person past for PEA etc.) as short bullet-style sentence skeletons for the applicant "
    "to rewrite in their own words."
)
SYSTEM_FEEDBACK = (
    "You review the applicant's own draft of one Career Episode section against their Fact Sheet. "
    "Do NOT rewrite the section and do not write replacement paragraphs. Give short suggestions, each one or two "
    "plain sentences, with at most one short example sentence per suggestion that uses only Fact Sheet facts. "
    "Cover: clarity; tense and person for this section; Fact Sheet facts the text lacks; claims in the text that "
    "are not supported by the Fact Sheet (say so plainly). Use only the facts provided. If a fact is missing "
    "write [MISSING: what is needed]. Do not invent numbers, names, standards, results."
)
FEEDBACK_SCHEMA = {"type": "array", "items": {"type": "string"}}

LABELS = {
    "title": "project title", "location": "location", "duration": "duration", "role": "your role",
    "team": "solo or team", "team_size": "team size", "organisation": "organisation or university",
    "tools": "tools and software", "standards": "codes and standards", "steps": "work steps",
    "results": "results", "problems": "technical problems", "people": "people on the project",
    "learning": "what you gained",
}
# Fact Sheet fields each section is built from (used by the offline mock).
SECTION_FIELDS = {
    "intro": ("title", "location", "duration", "organisation", "team", "role"),
    "background": ("title", "organisation", "steps"),
    "objectives": ("title", "results"),
    "nature_of_work": ("role", "tools", "steps"),
    "org_chart": ("team", "team_size", "role", "people"),
    "duties": ("role", "steps"),
    "pea": ("steps", "tools", "standards", "results"),
    "problems": ("problems", "results"),
    "creative": ("results", "tools"),
    "team": ("team", "team_size", "role"),
    "codes": ("standards",),
    "summary": ("results", "role", "learning"),
}


def load_text(case_id, ce_no, key):
    return (db.kv_get(case_id, f"section:{ce_no}:{key}") or {}).get("text", "")


_BAD_CHAR = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]+")  # the model sometimes sends a NUL for a symbol such as the degree sign


def save_text(case_id, ce_no, key, text):
    """Save one section. A character a Word file cannot hold becomes a visible blank, so a lost symbol is never silent."""
    text = _BAD_CHAR.sub("[MISSING: a symbol was lost here, check the Fact Sheet]", text)
    db.kv_set(case_id, f"section:{ce_no}:{key}", {"text": text})


def _section(key):
    for s in templates.SECTIONS:
        if s["key"] == key:
            return s
    raise ValueError(f"unknown section {key!r}")


def fact_text(fields, name):
    v = fields.get(name)
    if isinstance(v, (list, tuple)):
        v = "; ".join(str(x).strip() for x in v if str(x).strip())
    return "" if v is None else str(v).strip()


def _facts(case_id, ce_no):
    facts = db.kv_get(case_id, f"facts:{ce_no}") or {}
    return {"fields": facts.get("fields") or {}, "qa": facts.get("qa") or []}


def _rule_text(key):
    return "\n".join(f"- {text}" for _, k, text in rules.LLM_RULES if k in (key, None))


def _mock_outline(sec, fields):
    lines = [f"- {s}" for s in sec.get("starters", [])]
    for name in SECTION_FIELDS.get(sec["key"], ()):
        v = fact_text(fields, name)
        lines.append(f"- {LABELS[name]}: {v}" if v else f"- [MISSING: {LABELS[name]}]")
    return "\n".join(lines)


def outline_for_section(case_id, ce_no, section_key):
    sec, facts = _section(section_key), _facts(case_id, ce_no)
    starters = "\n".join(f"- {s}" for s in sec.get("starters", []))
    prompt = (f"Section: {sec['label']}\nWhat this section needs: {sec['hint']}\n"
              f"Sentence starters from the template (use them as the skeleton):\n{starters}\n\n"
              f"Fact Sheet (the only facts you may use):\n{json.dumps(facts, ensure_ascii=True, indent=1)}\n\n"
              "Write the starter outline now: one short bullet per line.")
    out = llm.call("outline", prompt, system=SYSTEM_OUTLINE, case_id=case_id,
                   mock=lambda: _mock_outline(sec, facts["fields"]))
    return str(out).strip()


def _mock_feedback(sec, fields, text):
    absent = [LABELS[n] for n in SECTION_FIELDS.get(sec["key"], ())
              if fact_text(fields, n) and fact_text(fields, n).lower() not in text.lower()]
    if absent:
        facts_tip = ("Your Fact Sheet has " + ", ".join(absent) + " but this text does not mention it. "
                     "Add it only if it belongs in this section.")
    else:
        facts_tip = "Check each claim against your Fact Sheet and remove anything you cannot back with your own record."
    return [
        "Check the voice: first person past (for example, 'I calculated ...'), not 'we' or a general statement.",
        facts_tip,
    ]


def feedback(case_id, ce_no, section_key, text):
    sec, facts = _section(section_key), _facts(case_id, ce_no)
    prompt = (f"Section: {sec['label']}\nWhat this section needs: {sec['hint']}\n"
              f"Rules for this section:\n{_rule_text(section_key) or '(none)'}\n\n"
              f"Fact Sheet:\n{json.dumps(facts, ensure_ascii=True, indent=1)}\n\n"
              f"Applicant's draft:\n<<<\n{text}\n>>>\n\n"
              "Return a JSON list of at most 6 short suggestions. Do not rewrite the section.")
    out = llm.call("feedback", prompt, system=SYSTEM_FEEDBACK, schema=FEEDBACK_SCHEMA, case_id=case_id,
                   mock=lambda: _mock_feedback(sec, facts["fields"], text))
    return [str(s).strip() for s in out if str(s).strip()] if isinstance(out, list) else []
