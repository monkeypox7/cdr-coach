"""Engineering reasoning for one CE, built only from verified evidence (CLAUDE.md boundary: never invent).

A link says why, in the client's own terms: decision, reason, effect. It is kept only when every quote it rests on is in
the client's Fact Sheet or answers, a link that joins two facts quotes both, and its sentence states no number or standard
code its quotes lack. Where an expert reader would ask "why?" and the facts do not say, the answer is a gap: a short ask
shown in the draft as a [MISSING: why ...] blank, never a guessed reason. Offline there are no links, only asks.
"""
import json
import re

from . import db, llm, rules

WHERE = ("pea", "problems", "creative", "codes")  # the sections whose template parts ask "why"
KINDS = ("choice", "cause_effect", "check", "tradeoff")
BASIS = ("stated", "derived")  # stated = the client wrote the reason; derived = it only joins two facts the client gave
MAX_LINKS = 3  # per section
MAX_ASK = 160
MIN_QUOTE = 5  # normalised characters; a shorter quote proves nothing
_SEEDS = ("steps", "parameters", "results", "problems", "standards", "creative_idea")

SYSTEM = (
    "You are a senior engineer helping a client explain WHY they did their own project work. You see only the client's "
    "Fact Sheet and their answers. Build reasoning links: decision, then reason, then effect, for these sections: "
    "pea (why a parameter, method or step was chosen), problems (how the cause led to the fix and what the fix changed), "
    "creative (why the idea works better than the usual way), codes (which requirement of a standard applied and what "
    "it decided). A link is 'stated' when the client wrote the reason, and 'derived' when it only joins two facts the "
    "client gave, for example a fix that removes the stated cause or a result that meets a stated value. Write each "
    "link in first person, past tense, one or two plain sentences, as a careful engineer would. Every link lists its "
    "evidence as exact quotes copied word for word from the facts; a derived link needs at least two. Never add a "
    "reason, cause, trade-off, number, name or standard that is not in the facts, never present textbook knowledge as "
    "the client's own thinking, and do not do arithmetic. Where an expert reader would ask why or how and the facts do "
    "not answer it, add a gap instead of a link: at most one per section, 'missing' says what the client must tell us, "
    "short, in the client's own words, starting with why, how or which. Add no gap for what the facts already answer. "
    "Fewer sound links beat many weak ones; return none if the facts support none."
)
_STR = {"type": "string"}
SCHEMA = {"type": "object", "required": ["links", "gaps"], "properties": {
    "links": {"type": "array", "items": {"type": "object", "required": ["section", "kind", "basis", "text", "evidence"],
              "properties": {"section": {"type": "string", "enum": list(WHERE)},
                             "kind": {"type": "string", "enum": list(KINDS)},
                             "basis": {"type": "string", "enum": list(BASIS)}, "text": _STR,
                             "evidence": {"type": "array", "items": _STR}}}},
    "gaps": {"type": "array", "items": {"type": "object", "required": ["section", "missing"],
             "properties": {"section": {"type": "string", "enum": list(WHERE)}, "missing": _STR}}}}}

_WHY = re.compile(r"\b(?:because|since|so that|in order to|due to|"
                  r"to (?:avoid|reduce|ensure|meet|keep|limit|prevent|increase|improve))\b", re.I)


def _norm(s):
    return re.sub(r"\W+", " ", str(s).lower()).strip()


def _pool(fl, qa):
    """All the text the client's facts hold: Fact Sheet values and answered questions. Quotes are checked against it."""
    vals = [v for x in fl.values() for v in (x if isinstance(x, list) else [x])]
    return " ".join(str(v) for v in vals + [a["a"] for a in qa if a["a"]])


def _prompt(fl, qa):
    answers = "\n".join(f"- Q: {x['q']} A: {x['a']}" for x in qa if x["a"]) or "(none)"
    return ("FACT SHEET (the only facts that exist):\n" + json.dumps(fl, ensure_ascii=True, indent=1)
            + "\n\nANSWERS THE CLIENT GAVE:\n" + answers
            + "\n\nReturn JSON: {\"links\": [...], \"gaps\": [...]} for the sections " + ", ".join(WHERE) + ".")


def _backed(text, refs):
    """True when `text` states no number and no standard code that `refs` (the quotes) lack."""
    ref = " ".join(refs)
    return set(rules.nums(text)) <= set(rules.nums(ref)) and rules._codes(text) <= rules._codes(ref)


def clean(out, pool):
    """Keep only what the Fact Sheet backs. -> {"links": [...], "gaps": [...]}; never raises on a bad model answer.
    shortcut: spelled-out numbers ("twice") and a reason hidden in a quote's wording are not seen; upgrade if a live run shows it."""
    out = out if isinstance(out, dict) else {}
    have, links, seen, per = _norm(pool), [], set(), {}
    for x in out.get("links") if isinstance(out.get("links"), list) else []:
        if not isinstance(x, dict):
            continue
        sec, text, ev = x.get("section"), str(x.get("text") or "").strip(), x.get("evidence")
        quotes = {_norm(q): q.strip() for q in ev if isinstance(q, str)} if isinstance(ev, list) else {}
        if (sec in WHERE and x.get("kind") in KINDS and x.get("basis") in BASIS and text and quotes
                and all(len(n) >= MIN_QUOTE and n in have for n in quotes)
                and (x["basis"] == "stated" or len(quotes) >= 2) and _backed(text, quotes.values())
                and _norm(text) not in seen and per.get(sec, 0) < MAX_LINKS):
            seen.add(_norm(text))
            per[sec] = per.get(sec, 0) + 1
            links.append({"section": sec, "kind": x["kind"], "basis": x["basis"], "text": text,
                          "evidence": list(quotes.values())})
    gaps = {}
    for x in out.get("gaps") if isinstance(out.get("gaps"), list) else []:
        sec = x.get("section") if isinstance(x, dict) else None
        ask = re.sub(r"\s+", " ", str((x or {}).get("missing") or "") if isinstance(x, dict) else "").strip().rstrip(".?")
        if (sec in WHERE and sec not in gaps and MIN_QUOTE <= len(ask) <= MAX_ASK and not set("[]") & set(ask)
                and _backed(ask, [pool])):
            gaps[sec] = ask
    return {"links": links, "gaps": [{"section": s, "missing": m} for s, m in gaps.items()]}


def _applied(std, rest):
    """True when the facts say how a standard was used: a reason or 3+ more words beside its code, or a fact (`rest`,
    normalised) that names the code as a whole word."""
    code = rules._CODE.search(std)
    return bool(_WHY.search(std) or len(_norm(rules._CODE.sub("", std)).split()) >= 3
                or re.search(rf"\b{re.escape(_norm(code.group(0) if code else std))}\b", rest))


def _rest(fl, qa):
    return _norm(_pool({k: v for k, v in fl.items() if k != "standards"}, qa))


def _answered(fl, qa):
    """Sections whose reason the facts already hold: no ask is made for them, so no flag where nothing is missing."""
    rest = _rest(fl, qa)
    return {"pea": bool(fl["parameters"]) and all(_WHY.search(p) for p in fl["parameters"]),
            "creative": bool(_WHY.search(fl["creative_idea"])),
            "codes": bool(fl["standards"]) and all(_applied(s, rest) for s in fl["standards"])}


def _mock(fl, qa):
    """Offline answer: no reasons (they need the model), only the asks a reader would raise, at most one per section."""
    gaps, bare = [], next((p for p in fl["parameters"] if not _WHY.search(p)), "")
    if bare:
        gaps.append({"section": "pea", "missing": f"why you chose {bare}"})
    idea = fl["creative_idea"].rstrip(".")
    if idea and not _WHY.search(idea):
        gaps.append({"section": "creative", "missing": f"why {idea} works better than the usual way"})
    rest = _rest(fl, qa)
    std = next((x for x in fl["standards"] if not _applied(x, rest)), "")
    if std:
        gaps.append({"section": "codes", "missing": f"which requirement of {std} you applied and what it decided"})
    return {"links": [], "gaps": gaps}


def build(case_id, ce_no, f):
    """Reasoning links and gaps for one CE from its normalised Fact Sheet `f`. -> {"links": [...], "gaps": [...]}.
    Saved in kv `reasoning:<ce_no>` with a fingerprint, so the same facts never pay for a second model call. A section whose
    reason the facts already give gets no ask, also not from the model (`_answered`). No facts,
    or a failed call, gives nothing: the draft is still written, only without reasoning, and asks again next run."""
    fl, qa = f["fields"], f["qa"]
    if not any(fl[k] for k in _SEEDS):
        return {"links": [], "gaps": []}
    prompt = _prompt(fl, qa)
    fp = llm.fingerprint(llm.models(), SYSTEM, prompt)
    saved = db.kv_get(case_id, f"reasoning:{ce_no}") or {}
    if saved.get("fp") == fp:
        return {"links": saved["links"], "gaps": saved["gaps"]}
    try:
        got = llm.call("reasoning", prompt, system=SYSTEM, schema=SCHEMA, case_id=case_id, mock=lambda: _mock(fl, qa))
    except Exception:
        return {"links": [], "gaps": []}
    out = clean(got, _pool(fl, qa))
    done = _answered(fl, qa)
    out["gaps"] = [g for g in out["gaps"] if not done.get(g["section"])]
    db.kv_set(case_id, f"reasoning:{ce_no}", {"fp": fp, **out})
    return out
