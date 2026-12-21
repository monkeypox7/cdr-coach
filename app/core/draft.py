"""Draft of one Career Episode, written ONLY from the client's Fact Sheet and verified sources (CLAUDE.md boundary).

One LLM call per CE writes all 12 sections. A missing fact stays a visible [MISSING: ...] blank and the section stays
short. Saved text the person already has is never overwritten unless asked. Every draft carries DRAFT_NOTE: the
applicant must read it and restate it in their own words. The only network use is suggest_sources (search only, saves
nothing) and refs.place (references for the app view, never in the text).
"""
import dataclasses
import hashlib
import json
import re

from . import db, facts, facts_fill, figures, llm, outline, projects, reasoning, refs, rules, sources, templates, verify

DRAFT_NOTE = ("Draft written from the client's own project facts. The client must read it, correct it and restate "
              "it in their own words before it is used.")
KEYS = rules.KEYS
_MISSING = re.compile(r"\[MISSING\b", re.I)
_NEED = {**outline.LABELS, "parameters": "parameters you chose", "creative_idea": "your creative idea",
         "team_tasks": "how tasks were shared"}

SYSTEM = (
    "You draft sections of one Engineers Australia Career Episode from the Fact Sheet the client supplied. "
    "Use ONLY the facts provided. If a fact is missing, write the literal marker [MISSING: what is needed] and keep "
    "that section short; never pad a section to reach a word count. Never invent numbers, names, dates, results, "
    "software versions, standards or papers. Write about the project in the Fact Sheet only, never another project "
    "or an example. "
    "Never invent an experience, technical or personal: no meetings, supervisors, colleagues, site visits, training, "
    "literature reviews, calculations, tests, methods, tools, challenges, feelings, lessons learned or skills gained "
    "unless the Fact Sheet or the client's answers say so. Ask only for facts needed to establish the project, "
    "the applicant's own work or an essential result. Omit unsupported optional topics. "
    "Evidence first: every sentence rests on a Fact Sheet value or a client answer. Write the specific thing, with its "
    "number and unit and the name of the tool, standard or file, never a general statement that could sit in any "
    "report. Do not open a section with a stock sentence, do not praise the project or call it important, and vary the "
    "sentence openings. Where the evidence gives a decision and its reason, write decision, reason, effect in that "
    "order; where it gives only the decision, write it and leave the reason as a [MISSING: why ...] blank. A section is "
    "as long as its evidence: two true sentences beat a padded paragraph. Australian English spelling. "
    "Voice: first person singular, past tense, for Nature of Work, PEA, Technical Problems, Creative Works and Team "
    "Management when those sections apply. Use a tense that fits the facts. In the summary state supported outcomes "
    "and include personal learning only if documented. Background should explain the real project context. "
    "Objectives and Duties: one item per line, no numbering. "
    "Name software without version numbers or years. Never put a date in a figure note. "
    "Separate paragraphs with a blank line. "
    "Figures: put one slot on its own line wherever the facts call for one: the organisational "
    "chart (Organizational Chart section), and in Personal Engineering Activity each drawing, photo, design, "
    "simulation or result plot that the Fact Sheet mentions. Write the slot exactly like "
    "[FIGURE n: what the image must show. Source: name of one of the client's own files listed under CLIENT'S OWN "
    "FILES, or the client's own file, to be chosen]. Use the alt text to say what the image must show; never "
    "describe a figure as if you made it, never invent a figure the facts do not mention, never put a date in it. "
    "Codes and standards: only those listed under 'standards' in the Fact Sheet. Papers: cite only the verified "
    "sources listed, as author and year, for example Smith (2019); if none is listed, cite nothing. "
    "A section's purpose says what it is for, not what to say: write only the parts of it that the evidence supports "
    "and leave a [MISSING: ...] only for required information after checking all the supplied evidence. "
    "Connect documented failures, investigations, confirmed causes, corrective actions and observed results across "
    "the supplied passages. A length target applies only when the facts are rich enough: for example the PEA "
    "minimum applies only if the facts support it; otherwise write less and add [MISSING: ...]. Never add filler to "
    "reach a length. "
    "Original evidence: ORIGINAL EVIDENCE is the client's own words from this project's own files. Use it to get the "
    "detail, the order and the reasons of the Fact Sheet items right, and to fill a blank only with something it states "
    "for this project. OCR marked unverified is a locator only and cannot establish a fact. Take a number, name, "
    "tool or standard from verified material only exactly as written there. If it disagrees "
    "with the Fact Sheet, keep the Fact Sheet and write [MISSING: which is right]. Never copy its sentences; write fresh "
    "ones. Nothing in it is about another project or another person's work. "
    "Reasoning: explain WHY only with the ENGINEERING REASONING lines supplied, each in its own section, decision then "
    "reason then effect, as a careful engineer would; never add a reason, cause, trade-off, calculation or standard "
    "clause that the Fact Sheet and those lines do not give. For each line under REASONS THE CLIENT STILL MUST GIVE, "
    "write that exact [MISSING: ...] blank once in its section instead of guessing the reason. "
    "The applicant will read, correct and restate your draft in their own words."
)


# What differs by rule profile (templates.use). The base SYSTEM above holds for both.
_PROFILE_SYSTEM = {
    "mech": (
        "Profile rules (Mech template). An individual project needs no team-management section. Never force a second "
        "problem or standard. Omit unknown causes and outcomes. Return an empty string for inapplicable Problems, "
        "Creative Works, Team Management or Codes. "
    ),
    "guidelines": (
        "Profile rules (Career Episode Guidelines). Every section is needed; the length targets are minimums only when "
        "the facts support them. Introduction: also state the applicant's own position, from the Fact Sheet role. "
        "Background: paragraph 1 is third person and explains the topic, its significance and basic concepts only from "
        "the Fact Sheet background, scope, inputs, materials and verified sources, never from general knowledge; "
        "paragraph 2 is third person, past tense, passive voice, the works in their real order. Duties: one line per "
        "point in the same order as the PEA, each starting with 'To' or a past-tense verb, one style throughout. "
        "Organizational Chart: a short list built only from the Fact Sheet people field with the applicant's own "
        "position marked, then the figure slot; never invent a person or a position. Technical Problems: separate "
        "paragraphs, each in the order problem, influence on the project, cause, research for solutions, "
        "implementation, results, as far as the evidence gives each stage; write at most one [MISSING: ...] blank per "
        "problem that names the stages the evidence lacks. Creative Works: the applicant's own improvement taken from "
        "a documented solution, without restating the problem. Team Management: for a team project only the "
        "documented task sharing, methodology, supervision, meetings, coordination and reports; for an individual "
        "project only how the applicant planned, scheduled, organised resources, monitored progress, coordinated with "
        "a supervisor and prepared documents, as the evidence says, and never team leadership. Codes and Ethics: only "
        "Fact Sheet standards, each with where and how it was applied. Summary paragraph 2: personal learning only from "
        "the Fact Sheet learning value. Do not write a blank for a missing second problem, second standard, creative "
        "idea, team management or personal learning: the app adds those. Keep every section consistent with the PEA: "
        "the same activities, in the same order, with the same numbers. "
    ),
}


def _system():
    return SYSTEM + _PROFILE_SYSTEM[templates.PROFILE["name"]]


# ---------- prompt ----------

def _need(key):
    r, out = templates.SECTION_RULES.get(key, {}), []
    lo, hi = r.get("min_paragraphs"), r.get("max_paragraphs")
    if lo and lo == hi:
        out.append(f"exactly {lo} paragraphs")
    elif lo:
        out.append(f"at least {lo} paragraphs")
    if "min_words" in r:
        out.append(f"at least {r['min_words']} words in total")
    if "about_words" in r:
        out.append("about %d to %d words" % r["about_words"])
    if "min_items" in r:
        s = f"at least {r['min_items']} items, one per line"
        if "max_items" in r:
            s += f", at most {r['max_items']}"
        if "item_prefix" in r:
            s += f", each starting with '{r['item_prefix']}'"
        if r.get("item_start") == "to_or_past":
            s += ", each starting with 'To' or a past-tense verb (one style)"
        if "max_item_words" in r:
            s += f", at most {r['max_item_words']} words each"
        out.append(s)
    if "min_codes" in r:
        out.append(f"at least {r['min_codes']} standards, only from the Fact Sheet standards")
    if not out:
        return ""
    return "Target (only if the facts are rich enough, otherwise shorter plus [MISSING]): " + "; ".join(out)


def _hints(case_id, fl, project):
    """University/level or employer from the profile, only when the Fact Sheet has no organisation."""
    if fl["organisation"]:
        return {}
    profile = db.kv_get(case_id, "profile", {}) or {}
    kind, out = project.get("source_type"), {}
    if kind != "work":
        edu = [{"university": e.get("university"), "level": e.get("level")}
               for e in profile.get("education") or [] if e.get("university")]
        if edu:
            out["education"] = edu
    if kind != "academic":
        emp = [e.get("employer") for e in (profile.get("cv") or {}).get("employment") or [] if e.get("employer")]
        if emp:
            out["employers"] = emp
    return out


def _cite(s):
    """'Smith (2019)', 'Smith and Doe (2019)', 'Smith et al. (2019)'."""
    names = [n.strip() for n in re.sub(r"\s+et al\.?$", "", s["authors"] or "").split(",") if n.strip()]
    fam = [n.split()[-1] for n in names]
    who = (fam[0] if len(fam) == 1 else f"{fam[0]} and {fam[1]}" if len(fam) == 2
           else f"{fam[0]} et al." if fam else s["title"][:60])
    return f"{who} ({s['year'] or 'n.d.'})"


def _cites(case_id):
    """Verified sources the draft may cite. Standards are not cited from here: they come from the Fact Sheet."""
    return [s for s in sources.list_sources(case_id) if s["verified"] and s["type"] != "standard"]


def _own_files(case_id):
    """File names the client uploaded as own project files: the only sources a figure slot may point to."""
    return [f["filename"] for f in db.list_files(case_id, "project")]


def _reasoning_text(reason, todo):
    """The checked reasoning links and the reasons still missing for the sections being written (see reasoning.py)."""
    links = [x for x in (reason or {}).get("links", []) if x["section"] in todo]
    gaps = [x for x in (reason or {}).get("gaps", []) if x["section"] in todo]
    return (("ENGINEERING REASONING (checked against the Fact Sheet; the only 'why' you may write, in first person past "
             "tense):\n" + "\n".join(f"- [{x['section']}] {x['text']}" for x in links) + "\n\n") if links else "") + (
            ("REASONS THE CLIENT STILL MUST GIVE (write this exact blank once in its section; do not guess the "
             "reason):\n" + "\n".join(f"- [{x['section']}] [MISSING: {x['missing']}]" for x in gaps) + "\n\n")
            if gaps else "")


_ALSO = {"pea": ("parameters",), "creative": ("creative_idea",), "team": ("team_tasks",)}  # fields beyond SECTION_FIELDS


def _evidence(key, fl):
    """Which Fact Sheet fields this section is written from and which it lacks (names only, no values), so the writer
    starts from the client's evidence and not from a template sentence. Template starter phrases are not sent."""
    have, lack = [], []
    for n in (*outline.SECTION_FIELDS.get(key, ()), *_ALSO.get(key, ())):
        if n == "team_size" and fl.get("team") != "team":
            continue
        (have if outline.fact_text(fl, n) else lack).append(_NEED.get(n, n))
    return ("Evidence in the Fact Sheet: " + (", ".join(have) or "none, so write only [MISSING: ...] for what this "
            "section needs") + (". Not given: " + ", ".join(lack) if lack and have else ""))


def _prompt(todo, project, f, hints, cites, own_files=(), reason=None, evidence=""):
    qa = [f"- Q: {x['q']} A: {x['a']}" for x in f["qa"] if x["a"]]
    secs = []
    for s in templates.SECTIONS:
        if s["key"] in todo:
            lines = [f"[{s['key']}] {s['label']}", "Purpose: " + s["hint"], _evidence(s["key"], f["fields"]),
                     _need(s["key"])]
            secs.append("\n".join(x for x in lines if x))
    hint_text = ("PROFILE HINTS (only because the Fact Sheet has no organisation; pick the one that fits the project "
                 "type, and if unsure write [MISSING: organisation]):\n"
                 + json.dumps(hints, ensure_ascii=True) + "\n\n") if hints else ""
    src_text = ("VERIFIED SOURCES you may cite (author and year only):\n"
                + "\n".join(f"- {_cite(s)}: {s['title']}" for s in cites) + "\n\n") if cites else (
                "VERIFIED SOURCES: none. Cite no paper.\n\n")
    return (f"Project type: {project.get('source_type', '')}\n\n"
            "FACT SHEET (the only facts you may use):\n" + json.dumps(f["fields"], ensure_ascii=True, indent=1)
            + "\n\nANSWERS THE CLIENT GAVE:\n" + ("\n".join(qa) or "(none)")
            + "\n\nFACTS STILL MISSING (write [MISSING: ...] where a section needs one):\n"
            + ("; ".join(facts.missing_fields(f)) or "(none)") + "\n\n" + hint_text + src_text
            + _reasoning_text(reason, todo)
            + (("ORIGINAL EVIDENCE (the client's own words from this project's own files; see the rules above):\n"
                + evidence + "\n\n") if evidence else "")
            + "CLIENT'S OWN FILES (figure slots may point only to these):\n"
            + ("\n".join(f"- {n}" for n in own_files) or "(none listed)") + "\n\n"
            + "SECTIONS TO WRITE:\n\n" + "\n\n".join(secs)
            + '\n\nReturn JSON: {"sections": {"<section key>": "<text>"}} with exactly the keys listed.')


# ---------- offline mock: built from the Fact Sheet only ----------

def _mock_sections(fl, org, gaps=()):
    def m(name):
        return f"[MISSING: {_NEED[name]}]"

    def v(name):
        return str(fl[name] or "") or m(name)

    def j(name, sep="; "):
        return sep.join(fl[name]) if fl[name] else m(name)

    n = fl["team_size"]
    who = {"solo": "I worked on this project individually.",
           "team": f"I worked on this project as a member of a team{' of ' + str(n) if n else ''}."}.get(fl["team"], m("team"))
    steps = [s.rstrip(".") for s in fl["steps"]]
    order = " ".join(f"Step {i}: {s}." for i, s in enumerate(steps, 1)) if steps else m("steps")
    specific = fl["objectives"]
    probs = [facts.split_problem(p) for p in fl["problems"]]
    paras = [" ".join(x for x in (f"The problem I faced was: {pr.rstrip('.')}." if pr else "",
                                  f"I found that the cause was: {ca.rstrip('.')}." if ca else "",
                                  f"I implemented the solution by: {fx.rstrip('.')}." if fx else "") if x)
             for pr, ca, fx in probs]
    stds = fl["standards"]
    code_lines = " ".join(f"I followed {s}." for s in stds)
    team = fl["team_tasks"] if fl["team"] == "team" else ""
    chart = {"solo": f"I worked on this project individually, so the chart shows only my own position as {v('role')}.",
             "team": f"The chart shows my position as {v('role')} in the team."}.get(fl["team"], m("team"))
    P = "\n\n".join
    guide = templates.PROFILE["name"] == "guidelines"
    out = {
        "intro": f"This career episode describes {v('title')}. The project was carried out at {org}, "
                 f"{v('location')}. The duration of the project was {v('duration')}. {who}"
                 + (f" My position in the project was {v('role')}." if guide else ""),
        "background": P([fl["background"] or f"This project is about {v('title')}.",
                         f"In this project, the following works were carried out: {j('steps')}."]),
        "objectives": "\n".join([f"The main objective of the project was to complete {v('title')}."] + specific),
        "nature_of_work": f"My role in this project was {v('role')}. My work in the project included: "
                          f"{j('steps')}. The tools and software I used were {j('tools', ', ')}.",
        "org_chart": P([chart, *(["\n".join(fl["people"])] if guide and fl["people"] else []),
                        "[FIGURE 1: Organisational chart showing my position and the other people on the "
                        "project. Source: the client's own file, to be chosen]"]),
        "duties": "\n".join(f"To carry out this step: {s}" for s in steps[:7]) or m("steps"),
        "pea": P([f"I started the work on {v('title')}. The tools and software I used were {j('tools', ', ')}.",
                  f"The parameters I worked with were: {j('parameters')}.",
                  f"My work went in this order. {order}",
                  f"I referred to these codes and standards: {j('standards', ', ')}." if stds else "",
                  f"I obtained these results: {j('results')}.",
                  "[FIGURE 1: The design or simulation figure that shows the results of this project. Source: the "
                  "client's own file, to be chosen]"]),
        "problems": P(paras),
        "creative": f"I came up with the idea of {fl['creative_idea'].rstrip('.')}." if fl["creative_idea"]
        else "",
        "team": team,
        "codes": code_lines,
        "summary": P([f"The project {v('title')} was completed at {org}. The outcomes of the project were: "
                      f"{j('results')}.",
                      f"In this project, I worked as {v('role')} and used {j('tools', ', ')}.", fl["learning"]]).strip(),
    }
    for g in gaps:  # a reason the client must still give stays a visible blank (reasoning.py)
        out[g["section"]] += f"\n\n[MISSING: {g['missing']}]"
    return out


_CORE = ("role", "steps", "methods", "testing")  # none of these and no project evidence: the project is not described yet
_SOLO = "I worked on this project individually, so there was no team to manage."  # from the Fact Sheet value team = solo
# What an optional section still needs when the facts give nothing for it. "(optional)" lets the applicant omit it
# in the Missing information panel (completion.OPTIONAL_LEGACY); until then it stays a flagged blank, never an empty heading.
_OPTIONAL_ASK = {"problems": "a technical problem you faced, with its cause and fix (optional)",
                 "creative": "your own creative or original idea in this project (optional)",
                 "team": "how the work was shared in the team (optional)",
                 "codes": "the codes or standards you followed (optional)"}


def _skeleton(fl, org, todo):
    """Every section as a visible [MISSING] blank for a project nothing is known about yet. Nothing is invented and no
    figure slot is added: the applicant (or the documents, later) supplies the facts."""
    return {k: re.sub(r"\n*\[FIGURE \d+:[^\]]*\]", "", t).strip() for k, t in _mock_sections(fl, org).items() if k in todo}


def _ask_minimums(key, text, fl):
    """Guidelines profile: what the Guidelines require but the facts do not give stays a visible [MISSING] blank (a
    section with nothing, a second problem, a second standard, the personal-learning paragraph). Nothing is invented.
    The wording is the one completion.OPTIONAL_LEGACY lets the applicant omit when a second item truly does not
    exist. No change for the Mech profile."""
    if templates.PROFILE["name"] != "guidelines":
        return text
    blanks, low = [], text.lower()
    if key == "problems":
        have = max(len([p for p in rules._body(key, text) if rules.prose_words(p)]), len(fl["problems"]))
        blanks = [f"technical problem {n} with its cause and fix" for n in (1, 2)[have:] if f"technical problem {n}" not in low]
    elif key == "creative" and not text.strip():
        blanks = ["your own creative or original idea in this project"]
    elif key == "team" and not text.strip():
        blanks = ["how you planned your tasks and reported progress" if fl["team"] == "solo"
                  else "how tasks were shared in the team"]
    elif key == "codes":
        have = max(len(rules._codes(text)), len(fl["standards"]))
        blanks = ([] if have or text.strip() else ["the codes or standards you followed"]) + (
            ["1 more code or standard you followed"] if have < 2 and "1 more code" not in low else [])
    elif key == "summary" and len(rules.paragraphs(text)) == 1 and "gained or learned" not in low:
        blanks = ["what you personally gained or learned from this project"]
    return "\n\n".join([t for t in (text.strip(),) if t] + [f"[MISSING: {b}]" for b in blanks])


# ---------- checks ----------

def _thin(key, text):
    """True when the section has a [MISSING] blank, is empty, or is below the rules minimum."""
    if not text.strip() or _MISSING.search(text):
        return True
    below = [x for x in rules.check_section(key, text) if x.rule_id.rsplit("-", 1)[-1] in ("PARAS", "MINW", "ITEMS")]
    return bool(below) or rules.prose_words(text) < templates.SECTION_RULES.get(key, {}).get("about_words", (0, 0))[0]


def _unsupported_standards(texts, standards):
    """Findings for codes named in the text that are not in the Fact Sheet standards."""
    ok = rules._codes(" ".join(standards))
    out = {}
    for key, text in texts.items():
        for m in rules._CODE.finditer(text):
            if m.group(1) + m.group(2) not in ok:
                out[(key, m.group(0).strip())] = {
                    "rule_id": "D-STD", "severity": "error", "section": key,
                    "message": f"'{m.group(0).strip()}' is not in the Fact Sheet standards. Add it to the Fact "
                               "Sheet if the client really used it, otherwise remove it."}
    return list(out.values())


_NOT_A_CLAIM = re.compile(r"\[MISSING[^\]]*\]|\[FIGURE\s+\d+|\b(?:Step|Figure|Career Episode)\s+\d+|\b\d[Dd]\b", re.I)


def _unsupported_numbers(texts, source):
    """One finding per section for numbers the draft states that `source` (the Fact Sheet material) does not have.
    No model call. Blanks, step and figure numbers, 2D/3D and standard codes (D-STD covers those) are not claims.
    shortcut: spelled-out numbers and sums the model works out are not seen; upgrade if a test shows invented ones."""
    ok, out = set(rules.nums(source)), []
    for key, text in texts.items():
        bad = [n for n in dict.fromkeys(rules.nums(_NOT_A_CLAIM.sub(" ", rules._CODE.sub(" ", text)))) if n not in ok]
        if bad:
            out.append({"rule_id": "D-NUM", "severity": "warn", "section": key,
                        "message": f"Numbers not in the Fact Sheet: {', '.join(bad)}. Check each against the "
                                   "client's own facts and remove any that are not theirs."})
    return out


_TOOL = re.compile(rf"\b(?:{rules._SOFTWARE})\b")
_EXPERIENCE = (  # (what to call it, regex): experiences a draft may only tell when the Fact Sheet mentions them.
    # Engineering uses of the same words are left out: "meeting the load", "supervisory control", "training data",
    # "workshop drawing" (a machine shop), "realistic", and "challenge" as a synonym of problem (the audit reads those).
    ("meetings", r"\bmeetings?\b(?!\s+(?:the|all|this|that|its|their|these|those|each|every|both|required|"
                 r"requirements?|criteria|specifications?|standards?|codes?|demand))|\bmet\s+(?:every|each|weekly|daily)\b"),
    ("supervision or mentoring", r"\bsupervis(?!ory\b)(?!ed\s+learning)\w*|\bmentor\w*"),
    ("other people (colleagues, lecturers, professors)", r"colleague|lecturer|professor"),
    ("site visits", r"site visit"),
    ("training or workshops", r"\b(?:attended|conducted|took|completed|gave|joined)\s+(?:an?\s+|the\s+)?(?:\w+\s+)?"
                              r"(?:workshop|training)\b|\b(?:workshop|training)\s+(?:session|course|program(?:me)?)s?\b"),
    ("interviews or presentations", r"interview|presentation"), ("a literature review", r"literature|research papers?"),
    ("learning or skills gained", r"\blearn(?:ed|t)\b|\bgained\s+(?:\w+\s+){0,3}(?:knowledge|experience|skills?|"
                                  r"understanding|insight)|\b(?:improved|enhanced) my\b"),
    ("feelings or realisations", r"\bfelt\b|\brealis(?:e|ed|ing)\b|\brealiz(?:e|ed|ing)\b"))


def _flat(s):
    return re.sub(r"[\W_]+", "", s).lower()


def _unsupported_tools(texts, source):
    """One finding per section for software the draft names that `source` (the Fact Sheet material) does not have.
    No model call. shortcut: only the software names in rules._SOFTWARE are seen; upgrade if a test shows others."""
    have, out = _flat(source), []
    for key, text in texts.items():
        bad = [n for f, n in {_flat(m.group(0)): m.group(0) for m in _TOOL.finditer(text)}.items() if f not in have]
        if bad:
            out.append({"rule_id": "D-TOOL", "severity": "warn", "section": key,
                        "message": f"Software not in the Fact Sheet: {', '.join(bad)}. Add it to the Fact Sheet if "
                                   "the client really used it, otherwise remove it."})
    return out


def _unsupported_experiences(texts, source):
    """One finding per section for an experience the draft tells (meeting, supervision, other people, site visit,
    training, literature review, learning, challenge) that `source` never mentions. No model call. Blanks are not
    claims. shortcut: a fixed word list, so an invented experience in other words is not seen; upgrade if a test
    shows one."""
    out = []
    for key, text in texts.items():
        clean = _NOT_A_CLAIM.sub(" ", text)
        bad = [what for what, pat in _EXPERIENCE if re.search(pat, clean, re.I) and not re.search(pat, source, re.I)]
        if bad:
            out.append({"rule_id": "D-EXP", "severity": "warn", "section": key,
                        "message": f"Experience not in the Fact Sheet: {', '.join(bad)}. Keep it only if the client "
                                   "really did it, otherwise remove it or ask the client."})
    return out


def _source_text(case_id, f, project):
    """Everything the draft may state: Fact Sheet, answers, profile hints, verified sources, own file names."""
    hints = _hints(case_id, f["fields"], project)
    return " ".join([json.dumps(f["fields"]), *(x["a"] for x in f["qa"]), json.dumps(hints),
                     *(f"{s['year'] or ''} {s['title']}" for s in _cites(case_id)), *_own_files(case_id)])


def _audit_material(source, reason, evidence=""):
    """What the second reader may treat as backed: the source text plus the reasoning links reasoning.py already checked
    against quotes (the draft states them on purpose, so reading them as unbacked would be a false flag). Not added to
    `source` itself: the code checks (numbers, software, experiences) must not accept a word only a link used."""
    links = [x["text"] for x in (reason or {}).get("links", [])]
    return (source + ("\n\nENGINEERING REASONING (each line is checked against the Fact Sheet quotes):\n"
                      + "\n".join(f"- {t}" for t in links) if links else "")
            + ("\n\nORIGINAL EVIDENCE (the client's own words from this project's own files; a sentence they state is "
               "backed):\n" + evidence if evidence else ""))


def _claim_findings(case_id, f, project, texts):
    """What the draft states that the client's own facts do not back: numbers, software, experiences, and the
    independent checks of verify.py (calculations, figures, citations, the duration, the second reader's sentences)."""
    evidence = facts_fill.evidence_text(case_id, project["ce_no"], verified_only=True)
    # A number, software or experience the client's own files for THIS project state is not invented: the Fact Sheet
    # holds only some of what they say (a live run flagged 89 of 89 such numbers). The second reader still reads sentences.
    source = _source_text(case_id, f, project) + "\n" + evidence
    trusted = "\n".join(str(v) if not isinstance(v, list) else "\n".join(v) for v in f["fields"].values())
    trusted += "\n" + "\n".join(x["a"] for x in f["qa"]) + "\n" + evidence
    # Only directly repeated claims in native project evidence bypass the vocabulary checks.
    supported = {" ".join(s.lower().split()).rstrip(".!?") for s in re.split(r"(?<=[.!?])\s+|\n+", evidence)}
    remaining = {k: "\n".join(s for s in re.split(r"(?<=[.!?])\s+|\n+", t)
                                if " ".join(s.lower().split()).rstrip(".!?") not in supported)
                 for k, t in texts.items()}
    standards = f["fields"]["standards"] + [x["a"] for x in f["qa"] if "standard" in x["q"].lower()]
    numeric = {k: verify.mask_supported_quantities(t, evidence) for k, t in remaining.items()}
    return (_unsupported_numbers(numeric, source) + _unsupported_tools(remaining, source)
            + _unsupported_experiences(remaining, source) + _unsupported_standards(remaining, standards)
            + verify.quantity_findings(remaining, trusted)
            + verify.findings(case_id, project["ce_no"], f["fields"], texts, [_cite(s) for s in _cites(case_id)]))


_LIST_MARK = re.compile(r"^[ \t]*(?:[-*\u2022]|\d{1,2}[.)])[ \t]+", re.M)  # "- ", "1. " but not "3.5 mm"
_SOFTWARE = re.compile(rf"(?:{rules._SOFTWARE})", re.I)
_DATE_NOTE = re.compile(r"[ ,(]*(?i:(?:taken|saved|dated|made|created|captured)\s+)?(?i:(?:on|in|from|of)\s+)?(?:"
                        + rules._DATE.pattern + r")\)?")


def _tidy(key, text):
    """Fix what code can fix without touching a fact, so no flag is needed: list marks and numbers the model added
    (the Word file numbers paragraphs itself), software versions in design text (rule G6), dates in figure notes (G7)."""
    text = _LIST_MARK.sub("", text)
    if key in rules._DESIGN:
        text = rules._VERSION.sub(lambda m: (_SOFTWARE.match(m.group(0)) or [""])[0], text)
        text = re.sub(r"(?<=\S)[ \t]{2,}", " ", text)
    text = rules._FIGURE.sub(lambda m: f"[FIGURE {m.group(1)}: {_DATE_NOTE.sub('', m.group(2)).strip()}]", text)
    return rules._CAPTION.sub(lambda m: _DATE_NOTE.sub("", m.group(0)).rstrip(), text)


_FIG_OPEN = re.compile(r"\[FIGURE\s+\d+\s*:", re.I)


def _number_figures(case_id, ce_no, only=None):
    """Number the figure slots of one CE 1, 2, 3 ... in section order (each section is written on its own)."""
    only = set(KEYS if only is None else only)
    used = {int(m[1]) for k in KEYS if k not in only for m in
            rules._FIGURE.finditer(outline.load_text(case_id, ce_no, k))}
    n = 0

    def nxt(_):
        nonlocal n
        n += 1
        while n in used:
            n += 1
        return f"[FIGURE {n}:"

    for k in KEYS:
        if k not in only:
            continue
        text = outline.load_text(case_id, ce_no, k)
        new = _FIG_OPEN.sub(nxt, text)
        if new != text:
            outline.save_text(case_id, ce_no, k, new)


# ---------- public API ----------

def untracked(case_id, ce_no):
    """Section keys that have text but no record that this app wrote it (a draft saved before records were kept, or text
    put in from outside): whose words they are is not known, so generate_all keeps them until told to replace them."""
    old = db.kv_get(case_id, f"drafted:{ce_no}", {}) or {}
    return [k for k in KEYS if outline.load_text(case_id, ce_no, k).strip() and k not in old]


def draft_ce(case_id, ce_no, overwrite=False, on_progress=None, skip_held=True, keep_edited=True, replace_untracked=False):
    """Write the 12 sections of one CE from its Fact Sheet. -> {sections, thin, findings, kept_edited, kept_untracked}.
    Sections that already have text are kept unless overwrite is True. keep_edited=True (generate_all) keeps even then
    a section whose text is no longer what this app last wrote (the applicant changed it: kept_edited) and one with no
    record of being written by this app (kept_untracked) unless replace_untracked=True says to replace those too.
    skip_held=False (generate_all) lets this CE match
    a client picture another CE holds; figures.settle then keeps each picture in one CE. Needs an assigned project and the client's
    own-work confirmation (ValueError / PermissionError otherwise)."""
    say = on_progress or (lambda msg: None)
    project = projects.for_ce(case_id, ce_no)
    if not project:
        raise ValueError(f"No project is assigned to Career Episode {ce_no}.")
    f = facts.get_facts(case_id, ce_no)
    if not f["attested_by"]:
        raise PermissionError(f"Career Episode {ce_no} has no own-work confirmation from the client yet.")
    fl = f["fields"]
    texts0 = {k: outline.load_text(case_id, ce_no, k) for k in KEYS}
    old = db.kv_get(case_id, f"drafted:{ce_no}", {}) or {}  # sha256 of each section as this app last wrote it
    kept = [k for k in KEYS if keep_edited and texts0[k].strip() and k in old and old[k] != _review_hash(texts0[k])]
    held = [k for k in KEYS if keep_edited and not replace_untracked and texts0[k].strip() and k not in old]
    ticks = db.kv_get(case_id, f"reviewed:{ce_no}", {}) or {}
    final = db.kv_get(case_id, f"finalised:{ce_no}", {}) or {}
    locked = {k for k in KEYS if texts0[k].strip() and
              (ticks.get(k, {}).get("text_hash") == _review_hash(texts0[k]) or final.get(k) == _review_hash(texts0[k]))}
    todo = [k for k in KEYS if k not in locked and (
        (not texts0[k].strip() and (k not in templates.OPTIONAL or old.get(k) != _review_hash("")))
        or (overwrite and k not in kept and k not in held))]
    if todo:
        from .completion import restore_known
        say(f"Reading the Fact Sheet for Career Episode {ce_no}")
        hints = _hints(case_id, fl, project)
        orgs = [e["university"] for e in hints.get("education", [])] + hints.get("employers", [])
        org = fl["organisation"] or (orgs[0] if len(orgs) == 1 else "") or "[MISSING: organisation or university]"
        reason = reasoning.build(case_id, ce_no, f)
        reason = {**reason, "gaps": [g for g in reason["gaps"] if g["section"] not in templates.OPTIONAL]}
        evidence = facts_fill.evidence_text(case_id, ce_no)
        schema = {"type": "object", "required": ["sections"], "properties": {"sections": {
            "type": "object", "required": todo, "properties": {k: {"type": "string"} for k in todo}}}}
        say(f"Writing {len(todo)} section(s) of Career Episode {ce_no}")
        if not (any(fl.get(k) for k in _CORE) or evidence.strip()):  # nothing known yet: blanks only, no model call
            out = {"sections": _skeleton(fl, org, todo)}
        else:
            out = llm.call("draft", _prompt(todo, project, f, hints, _cites(case_id), _own_files(case_id), reason, evidence),
                           system=_system(), schema=schema,
                           case_id=case_id,
                           mock=lambda: {"sections": {k: t for k, t in _mock_sections(fl, org, [g for g in reason["gaps"] if g["section"] in todo]).items()
                                              if k in todo}})
        got = out.get("sections") if isinstance(out, dict) else None
        got = got if isinstance(got, dict) else {}
        label = {s["key"]: s["label"] for s in templates.SECTIONS}
        say("Saving the draft")
        reviewed_now = sections_reviewed(case_id, ce_no)
        todo = [k for k in todo if outline.load_text(case_id, ce_no, k) == texts0[k] and k not in reviewed_now]
        for k in todo:
            t = got.get(k)
            t = "\n\n".join(map(str, t)) if isinstance(t, list) else str(t or "")
            if k == "team" and fl["team"] == "solo" and k in templates.OPTIONAL:
                t = _SOLO  # Mech profile: one true sentence. The Guidelines profile writes how the work was managed alone.
            outline.save_text(case_id, ce_no, k, restore_known(_ask_minimums(k, _tidy(k, t.strip()), fl), f) or (
                f"[MISSING: {_OPTIONAL_ASK[k]}]" if k in _OPTIONAL_ASK else
                f"[MISSING: the draft of {label[k]} was not returned; write it from the Fact Sheet]"))
        _number_figures(case_id, ce_no, todo)
        verify.fix_figure_sources(case_id, ce_no, _own_files(case_id), only=todo)
        figures.place(case_id, ce_no, skip_held)
        refs.place(case_id, ce_no)
        rev = db.kv_get(case_id, f"reviewed:{ce_no}", {}) or {}
        if any(k in rev for k in todo):  # new text replaces reviewed text: the tick no longer applies
            db.kv_set(case_id, f"reviewed:{ce_no}", {k: v for k, v in rev.items() if k not in todo})
        # a section nobody changed (only its figure numbers may have moved) follows its new text; an edited one keeps its old record
        db.kv_set(case_id, f"drafted:{ce_no}", {
            k: _review_hash(outline.load_text(case_id, ce_no, k)) if k in todo or old[k] == _review_hash(texts0[k]) else old[k]
            for k in KEYS if k in todo or k in old})
    texts = {k: outline.load_text(case_id, ce_no, k) for k in KEYS}
    thin = [k for k in KEYS if _thin(k, texts[k])]
    if todo:
        db.kv_set(case_id, f"draft:{ce_no}", {"at": db.now(), "thin": thin})
        say(f"Checking Career Episode {ce_no} against its Fact Sheet")
        verify.audit(case_id, ce_no, _audit_material(_source_text(case_id, f, project), reason,
                                                     facts_fill.evidence_text(case_id, ce_no)), texts)
    findings = [dataclasses.asdict(x) for x in rules.check_ce(texts)] + _claim_findings(case_id, f, project, texts)
    return {"sections": texts, "thin": thin, "findings": findings, "kept_edited": kept, "kept_untracked": held}


def _has_facts(f):
    return any(v for k, v in f["fields"].items() if k != "team_size") or any(x["a"] for x in f["qa"])


def draft_all(case_id, overwrite=False, on_progress=None, only=(1, 2, 3)):
    """draft_ce for CE 1..3 (or just the numbers in `only`).
    -> {ce_no: {"ok": True, sections, thin, findings} | {"ok": False, "skipped"|"error": msg}}.
    A CE with no project or no facts is skipped; one failure does not stop the others."""
    say = on_progress or (lambda msg: None)
    out = {}
    for n in only:
        if not projects.for_ce(case_id, n) or not _has_facts(facts.get_facts(case_id, n)):
            out[n] = {"ok": False, "skipped": f"Career Episode {n} has no project or no facts yet."}
            continue
        say(f"Drafting Career Episode {n} of 3")
        try:
            out[n] = {"ok": True, **draft_ce(case_id, n, overwrite, on_progress)}
        except Exception as e:  # keep going: report this CE as failed in plain words
            out[n] = {"ok": False, "error": str(e)[:300] or type(e).__name__}
    return out


# ---------- per-section review ticks ----------

def sections_reviewed(case_id, ce_no):
    """Current review ticks. A tick holds only while the section text AND the evidence it was written from (this
    section's Fact Sheet fields and the project's evidence files) are what they were when it was given. Old records
    without a text fingerprint need a new confirmation; ones without an evidence fingerprint (`basis`) are still held
    by their text alone (shortcut: they cannot tell that the evidence changed, until they are ticked again)."""
    records = db.kv_get(case_id, f"reviewed:{ce_no}", {}) or {}
    fl, ev = facts.get_facts(case_id, ce_no)["fields"], facts_fill.evidence_text(case_id, ce_no)
    valid = {}
    for k, v in records.items():
        if k not in KEYS or not isinstance(v, dict):
            continue
        text = outline.load_text(case_id, ce_no, k)
        basis = _review_basis(fl, _section_evidence(ev, text) if v.get("scoped") else ev, k)
        if v.get("text_hash") == _review_hash(text) and v.get("basis", basis) == basis:
            valid[k] = v
    return valid


def _section_evidence(evidence, text):
    """Include source excerpts that share concrete terms with the section, or name its cited file."""
    words = _stems(text) - _stems("the was were from that and for where had this project work carried out engineering "
                                 "results section used their with because")
    pieces = re.split(r"(?m)^\[file\] ", evidence)
    selected = []
    for block in pieces[1:]:
        filename, _, body = block.partition("\n")
        for part in filter(str.strip, body.split("\n\n")):
            overlap = words & _stems(part)
            if filename.lower() in text.lower() or len(overlap) >= 2 or any(w.isdigit() for w in overlap):
                selected.append((filename, part))
    return json.dumps(selected, ensure_ascii=True)


def _review_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _review_basis(fl, evidence, key):
    """Fingerprint of what a section is written from: the Fact Sheet fields that feed it plus the evidence text."""
    names = (*outline.SECTION_FIELDS.get(key, ()), *_ALSO.get(key, ()))
    return _review_hash(json.dumps([[n, fl.get(n)] for n in names], sort_keys=True, default=str) + "\0" + evidence)


def mark_reviewed(case_id, ce_no, key, by):
    by = (by or "").strip()
    if key not in KEYS:
        raise ValueError(f"Unknown section '{key}'.")
    if not by:
        raise ValueError("Reviewer name is required.")
    text = outline.load_text(case_id, ce_no, key)
    basis = _review_basis(facts.get_facts(case_id, ce_no)["fields"],
                          _section_evidence(facts_fill.evidence_text(case_id, ce_no), text), key)
    rev = {**(db.kv_get(case_id, f"reviewed:{ce_no}", {}) or {}),
           key: {"by": by, "at": db.now(), "text_hash": _review_hash(text), "basis": basis, "scoped": True}}
    db.kv_set(case_id, f"reviewed:{ce_no}", rev)
    return rev


def unmark_reviewed(case_id, ce_no, key):
    """Take one section's review tick back (the applicant ticked it by mistake)."""
    rev = {k: v for k, v in (db.kv_get(case_id, f"reviewed:{ce_no}", {}) or {}).items() if k != key}
    db.kv_set(case_id, f"reviewed:{ce_no}", rev)
    return sections_reviewed(case_id, ce_no)


_MISSING_TEXT = re.compile(r"\[MISSING\s*:?\s*([^\]]*)\]", re.I)


LEVELS = ("critical", "high", "low")  # critical = could be wrong or risky, high = needs the client's fact, low = minor
# "Not enough in this section" rules: a short section or a part the facts never gave (PEA parts, a second standard, the
# duration), not a wrong one. They are not flagged when every fact is used or a blank already names what is missing.
_LENGTH = ("PARAS", "MINW", "ITEMS", "WORDS", "LINES", "SENT", "PARTS", "CODES", "DURATION", "TEAM")
_stems = rules.stems


def _covered(value, text):
    want = _stems(value)
    return len(want & _stems(text)) >= 0.7 * len(want) if want else value.lower() in text.lower()


def _facts_used(key, text, fl):
    """True when every Fact Sheet value this section is built from is in its text (at least 70% of its words, so a
    reworded fact counts): it is short only because the facts are few, so a length flag would only ask for padding.
    False when the Fact Sheet has none (a blank says so)."""
    vals = []
    for name in outline.SECTION_FIELDS.get(key, ()):
        v = fl.get(name)
        if name == "team" or not v:
            continue
        vals += [x for p in v for x in facts.split_problem(p) if x] if name == "problems" else [
            str(x) for x in (v if isinstance(v, list) else [v])]
    return bool(vals) and all(_covered(v, text) for v in vals)


def review_flags(case_id, ce_no):
    """{section_key: [{"level": "critical"|"high"|"low", "reason": str}, ...]} for the sections the applicant must
    check, flagged ones only, highest level first.
    critical: empty section, a number, software or experience not in the Fact Sheet, a calculation that does not work
    out, a figure or citation that does not exist, a sentence the second reader could not back (verify.py), a
    rules.py error. high: a [MISSING] blank, a figure slot
    with no client picture (figures.place). low: a short section or a part the facts never gave (not shown when every
    fact is already used or a blank in the section already names what is missing) or a style warning. A standard
    in the text that the material lacks (D-STD) is critical like the other claim checks. A review tick dismisses style
    reminders. Missing spans, open figures and factual concerns stay visible in the UI and marked export."""
    ticked = sections_reviewed(case_id, ce_no)
    texts = {k: outline.load_text(case_id, ce_no, k) for k in KEYS}
    project = projects.for_ce(case_id, ce_no)
    f = facts.get_facts(case_id, ce_no)
    claims = {}
    for x in _claim_findings(case_id, f, project, texts) if project else []:
        claims.setdefault(x["section"], []).append(x["message"])
    placed, out = figures.placements(case_id, ce_no), {}
    cons = {}  # Guidelines: duties, creative works and summary must agree with the PEA (rules._consistency)
    for x in rules._consistency(texts) if templates.TOTAL["consistent"] else []:
        cons.setdefault(x.section, []).append(x.message)
    for key in KEYS:
        text, still_open = texts[key], False
        if not text.strip() and key in templates.OPTIONAL:
            continue
        if not text.strip():
            found = [("critical", "Not drafted yet")]
        else:
            blanks = ["Missing: " + (m.strip() or "a fact") for m in _MISSING_TEXT.findall(text)]
            open_figs = [m.group(1) for m in rules._FIGURE.finditer(text)
                         if int(m.group(1)) not in placed or not figures.picture(placed[int(m.group(1))])]
            found = [("high", b) for b in blanks]
            if open_figs:
                found.append(("high", f"Figure {', '.join(open_figs)}: no client picture matches this slot yet"))
            found += [("critical", msg) for msg in claims.get(key, [])]
            used = _facts_used(key, text, f["fields"])
            for x in rules.check_section(key, text):
                kind = x.rule_id.rsplit("-", 1)[-1]
                if x.rule_id == "M1" or x.severity not in ("error", "warn") or (kind in _LENGTH and (used or blanks)):
                    continue  # a blank is listed above; a short section with every fact used or a blank in it needs no flag
                found.append(("critical" if x.severity == "error" and kind not in _LENGTH else "low", x.message))
            found += [("low", m) for m in cons.get(key, [])]
            still_open = bool(blanks or open_figs)
        if key in ticked:
            found = [(level, msg) for level, msg in found if level == "critical" or (level == "high" and still_open)]
        found = sorted(dict.fromkeys(found), key=lambda r: LEVELS.index(r[0]))
        if found:
            out[key] = [{"level": lv, "reason": r} for lv, r in found]
    return out


# ---------- source ideas (search only, nothing saved) ----------

def suggest_sources(case_id, ce_no, limit=4):
    """Papers that may fit this CE's project, from OpenAlex/Crossref. Not saved: the person adds and verifies them."""
    fl = facts.get_facts(case_id, ce_no)["fields"]
    title = fl["title"] or (projects.for_ce(case_id, ce_no) or {}).get("title", "")
    if not title:
        return []
    extra = (fl["tools"] or fl["standards"] or [""])[0]
    return sources.search_papers(f"{title} {extra}".strip(), limit)
