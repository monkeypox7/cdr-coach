"""Fact sheet per Career Episode: questions for the client, structured fields, own-work attestation.

Stored in kv key "facts:<ce_no>" (see docs/ARCHITECTURE.md). Facts always belong to the project assigned to that
CE: if the assignment changes, the old facts are ignored. Problems are stored as one string each:
"Problem: ... | Cause: ... | Fix: ..." (use split_problem / join_problem).
"""
import re

from . import db, llm, projects

# key, label shown in the missing list, question to ask the client
FIELDS = [
    ("title", "Project title", "What was the exact title of this project?"),
    ("location", "Location", "Where was the project done (institution or site, city, country)?"),
    ("duration", "Duration", "When did it start and end (month and year), and about how many months did it take?"),
    ("role", "Your role", "What was your own role and position in this project?"),
    ("team", "Solo or team", "Did you work alone or in a team?"),
    ("team_size", "Team size", "How many people were in the team, including you?"),
    ("organisation", "Organisation", "Which university or company was this project done for?"),
    ("tools", "Tools and software", "Which tools, software and equipment did you use yourself?"),
    ("parameters", "Parameters", "Which parameters, inputs or design values did you choose or work with, and why?"),
    ("steps", "Steps in order", "What did you do yourself, step by step, from start to finish?"),
    ("results", "Results", "What were the results? Give numbers if you have them."),
    ("problems", "Technical problems",
     "If you encountered problems, record what happened, your investigation, confirmed causes, actions and observed results."),
    ("creative_idea", "Creative idea", "Did you come up with an idea, change or improvement of your own? What was it?"),
    ("team_tasks", "Team tasks",
     "How were tasks shared in the team, and how did you coordinate (meetings, reports, supervision)?"),
    ("standards", "Codes and standards", "Which codes or standards did you actually use, if any?"),
]
# More room for what the client's files state. Optional: never listed as missing, never asked as a question, so a
# project that has none of them is not marked incomplete. The draft writer and the reviewer read whatever is filled.
EXTRA = [
    ("background", "Background", "What situation or need was behind this project, in the client's own words?"),
    ("objectives", "Objectives", "What were the stated aims of the project?"),
    ("scope", "Scope and deliverables", "What did the project have to deliver (drawings, reports, models, a built item)?"),
    ("inputs", "Inputs and conditions",
     "Which given data, loads, site or operating conditions did the work start from?"),
    ("methods", "Methods and calculations",
     "Which methods, analyses or calculations did you carry out yourself, with their values?"),
    ("materials", "Materials and equipment", "Which materials, components or equipment were involved?"),
    ("constraints", "Constraints", "Which limits (cost, time, space, rules, safety, environment) shaped the work?"),
    ("alternatives", "Options considered", "Which options were compared, and why was one chosen?"),
    ("testing", "Testing and checks", "How was the work tested, verified or checked, and what did it show?"),
    ("supervision", "Review and supervision", "Who checked, guided or approved the work, and how?"),
    ("people", "People on the project",
     "Who else was on the project (supervisor, manager, team members, client), and what was each person's position?"),
    ("learning", "What you gained", "What did you personally learn or gain from this project?"),
    ("other_facts", "Other facts",
     "Any other fact the files state about this project that no item above holds (numbers, names, decisions)."),
]
ALL = FIELDS + EXTRA  # every field a Fact Sheet can hold; FIELDS alone are the required ones
LABEL = {k: label for k, label, _ in ALL}
QUESTION = {k: q for k, _, q in ALL}
TEXT_KEYS = ("title", "location", "duration", "role", "organisation", "creative_idea", "team_tasks", "background",
             "supervision", "learning")
LIST_KEYS = ("tools", "parameters", "steps", "results", "standards", "objectives", "scope", "inputs", "methods",
             "materials", "constraints", "alternatives", "testing", "people", "other_facts")

SYSTEM = (
    "You help a client recall their own engineering project for a Career Episode. Ask questions only. Never state, "
    "guess or suggest a fact or an answer. Use the project details only to word each question. Ask only about the "
    "listed items, in plain English, addressed to the client as 'you'."
)
SCHEMA = {"type": "object", "properties": {"questions": {"type": "array", "items": {"type": "string"}}},
          "required": ["questions"]}

_PROBLEM = re.compile(r"^Problem:(.*)\| Cause:(.*)\| Fix:(.*)$", re.S)


def join_problem(problem, cause, fix):
    parts = [re.sub(r"\s*[\r\n|]+\s*", " ", str(x)).strip() for x in (problem, cause, fix)]
    return "Problem: {} | Cause: {} | Fix: {}".format(*parts) if any(parts) else ""


def split_problem(text):
    """(problem, cause, fix). Text not in the stored format counts as a problem with no cause or fix yet."""
    m = _PROBLEM.match(str(text).strip())
    return tuple(g.strip() for g in m.groups()) if m else (str(text).strip(), "", "")


def empty_facts(project_id=""):
    return {"project_id": project_id, "qa": [], "attested_by": "", "attested_at": "",
            "fields": {"title": "", "location": "", "duration": "", "role": "", "team": "", "team_size": 0,
                       "organisation": "", "tools": [], "parameters": [], "standards": [], "steps": [],
                       "results": [], "problems": [], "creative_idea": "", "team_tasks": "",
                       **{k: [] if k in LIST_KEYS else "" for k, _, _ in EXTRA}}}


def _lines(v):
    items = v.splitlines() if isinstance(v, str) else (v or [])
    return [s for s in (str(x).strip() for x in items) if s]


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def _normalize(facts, project_id=""):
    """Fill defaults and clean values (strings stripped, line text split into lists, partial problems kept)."""
    facts = facts or {}
    out = empty_facts(facts.get("project_id") or project_id)
    fl = {**out["fields"], **(facts.get("fields") or {})}
    for k in TEXT_KEYS:
        fl[k] = str(fl[k] or "").strip()
    for k in LIST_KEYS:
        fl[k] = _lines(fl[k])
    fl["problems"] = [p for p in (join_problem(*split_problem(x)) for x in _lines(fl["problems"])) if p]
    fl["team"] = fl["team"] if fl["team"] in ("solo", "team") else ""
    fl["team_size"] = 1 if fl["team"] == "solo" else _int(fl["team_size"])
    out["fields"] = fl
    out["qa"] = [{"q": str(x.get("q") or "").strip(), "a": str(x.get("a") or "").strip()}
                 for x in facts.get("qa") or [] if str(x.get("q") or "").strip()]
    out["attested_by"] = str(facts.get("attested_by") or "").strip()
    out["attested_at"] = str(facts.get("attested_at") or "").strip()
    return out


def get_facts(case_id, ce_no):
    """Saved facts for the project now assigned to this CE (empty facts if none or the project changed)."""
    pid = (projects.for_ce(case_id, ce_no) or {}).get("id", "")
    stored = db.kv_get(case_id, f"facts:{ce_no}") or {}
    return _normalize(stored if stored.get("project_id") == pid else {}, pid)


def save_facts(case_id, ce_no, facts):
    pid = (facts or {}).get("project_id") or (projects.for_ce(case_id, ce_no) or {}).get("id", "")
    f = _normalize(facts, pid)
    db.kv_set(case_id, f"facts:{ce_no}", f)
    return f


def _gaps(fl):
    """[(key, answers still needed)] for normalized fields."""
    is_team = fl["team"] == "team"
    short = {
        "team": int(not fl["team"]),
        "team_size": 0,
        "team_tasks": int(is_team and not fl["team_tasks"]),
        "problems": 0,
        "standards": 0,
        "creative_idea": 0,
    }
    out = []
    for key, _, _ in FIELDS:
        n = short[key] if key in short else int(not fl[key])
        if n:
            out.append((key, n))
    return out


def missing_fields(facts):
    """Labels of required facts that are still empty. Attestation is separate (see attest)."""
    return [LABEL[k] for k, _ in _gaps(_normalize(facts)["fields"])]


def _base_questions(fl):
    out = []
    for key, n in _gaps(fl):
        if key == "problems":
            out += [f"{QUESTION[key]} (problem {3 - n + i} of 2)" for i in range(n)]
        else:
            out.append(QUESTION[key])
    return out


def generate_questions(case_id, project):
    """Questions to ask the client about this project, only for facts not answered yet."""
    ce = project.get("ce_no")
    f = get_facts(case_id, ce) if ce else _normalize({}, project.get("id", ""))
    base = _base_questions(f["fields"])
    if not base:
        return []
    known = "\n".join(f"- {e.get('note', '')}" for e in project.get("evidence") or [])
    prompt = (
        f"Project: {project.get('title', '')}\nType: {project.get('source_type', '')}\n"
        f"What we know: {project.get('description') or '(nothing yet)'}\nEvidence from the client:\n{known}\n\n"
        "Items still unanswered. Write one question per line item, keep the problem items as separate questions:\n"
        + "\n".join(f"- {q}" for q in base))
    out = llm.call("questions", prompt, system=SYSTEM, schema=SCHEMA, case_id=case_id,
                   mock=lambda: {"questions": base})
    qs = list(dict.fromkeys(q for q in (str(x).strip() for x in (out or {}).get("questions") or []) if q))
    return qs or base


def add_questions(case_id, ce_no, questions):
    """Keep answered questions, replace the unanswered ones with the new list."""
    f = get_facts(case_id, ce_no)
    kept = [x for x in f["qa"] if x["a"]]
    have = {x["q"] for x in kept}
    f["qa"] = kept + [{"q": q, "a": ""} for q in questions if q not in have]
    return save_facts(case_id, ce_no, f)


def attest(case_id, ce_no, by):
    """Record that the client personally did the work in the project assigned to this CE."""
    by = (by or "").strip()
    if not by:
        raise ValueError("Attestation needs the name of the person confirming it.")
    if not projects.for_ce(case_id, ce_no):
        raise ValueError(f"No project is assigned to CE {ce_no}.")
    f = get_facts(case_id, ce_no)
    f["attested_by"], f["attested_at"] = by, db.now()
    return save_facts(case_id, ce_no, f)


def g2_blockers(case_id):
    """Plain reasons gate G2 cannot be signed yet. Empty list = ready to sign."""
    ready, _ = projects.readiness(projects.load(case_id))
    if not ready:
        return ["3 real projects must be selected first (see the readiness panel)."]
    out = []
    for n in (1, 2, 3):
        f = get_facts(case_id, n)
        miss = missing_fields(f)
        if miss:
            out.append(f"CE {n} facts missing: {', '.join(miss)}.")
        if not f["attested_by"]:
            out.append(f"CE {n} has no own-work attestation.")
    return out
