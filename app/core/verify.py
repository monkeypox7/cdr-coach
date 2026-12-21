"""Independent checks of what a draft states, made apart from the model that wrote it (CLAUDE.md boundary: never invent).

Free checks, pure code: every calculation the text shows is recomputed here; figure slots and figure references;
citations; the Fact Sheet duration. One model pass (audit, a second reader, one call per drafted CE) reads the whole
draft against the Fact Sheet and names sentences that state something it lacks; code keeps a sentence only when it is
really in the draft. A finding is a dict like the ones in draft.py: {rule_id, severity, section, message}.
Nothing here rewrites a fact: a finding says what to check, and the only fix made is a made-up figure source name.
"""
import ast
import operator
import re

from . import db, figures, llm, outline, rules

STEP = "claim_audit"
_N = r"\d+(?:,\d{3})*(?:\.\d+)?"
_X = r"(?<![A-Za-z])[xX](?![A-Za-z])"  # "12 x 5"
_OP = rf"[-+*/\u00d7\u00f7]|{_X}"
_UNIT = r"\s?(?![xX]\b)[A-Za-z%\u00b0][\w/^.\u00b2\u00b3]{0,7}"  # kN, mm, m/s, N/mm2
_ATOM = rf"[+-]?{_N}"
_GROUP = rf"\(\s*{_ATOM}(?:\s*(?:{_OP})\s*{_ATOM})+\s*\)"
_TERM = rf"(?:{_GROUP}|{_ATOM})"
_EQ = re.compile(rf"(?<![\w.])(?P<lhs>{_TERM}(?:\s*(?:{_OP})\s*{_TERM})+)\s*=\s*(?P<rhs>[+-]?{_N})(?!\s*\^)(?P<pct>\s*%)?")
_FROM_TO = re.compile(rf"\bfrom\s+({_N})(?:{_UNIT})?\s+to\s+({_N})", re.I)
_CHANGE = re.compile(r"\b(?:increas|rose|rise|grew|rais|boost|reduc|decreas|fell|fall|drop|cut|sav|lower|shr[ai]nk|"
                     r"improv|gain)", re.I)
_PCT_NOUN = re.compile(r"(?:reduc|decreas|increas|sav|drop|rise|change|difference|improv|gain|cut|lower|higher|less|"
                       r"more|smaller|larger)", re.I)
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _finding(rule_id, section, message):
    return {"rule_id": rule_id, "severity": "warn", "section": section, "message": message}


def _sections(texts, rule_id, fn, *args):
    """One finding per section: fn(text, *args) gives the problems found in that section's text."""
    out = []
    for key, text in texts.items():
        bad = fn(text, *args)
        if bad:
            out.append(_finding(rule_id, key, " ".join(bad)))
    return out


def _digits(s):
    return len(s.split(".")[1]) if "." in s else 0


# ---------- calculations ----------

def _calc(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _calc(node.operand)
        return value if isinstance(node.op, ast.UAdd) else -value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_calc(node.left), _calc(node.right))
    raise ValueError("not plain arithmetic")


def _value(expr):
    expr = re.sub(r"(?<=\d),(?=\d{3})", "", expr).replace("\u00d7", "*").replace("\u00f7", "/")
    return _calc(ast.parse(re.sub(_X, "*", expr), mode="eval").body)


def _equation_errors(text):
    """'12 kN + 8 kN = 21 kN' -> a message: units are dropped and the sum is done again. A result may be rounded to the
    digits it shows (more slack only when the numbers have decimals), and 'a / b = 25%' is read as a percent."""
    out, text = [], re.sub(rf"(?<=\d){_UNIT}(?=\s*(?:{_OP}|=))", "", text)
    for m in _EQ.finditer(text):
        before = text[:m.start()].rstrip()
        if before and (before[-1] in "+-*/\u00d7\u00f7(^" or re.search(rf"{_X}$", before)):
            continue  # the tail of a longer expression ('a + 5 x 2 = 12', 'w L^2 / 8'): not an equation of its own
        try:
            want = _value(m["lhs"])
        except (ValueError, SyntaxError, ZeroDivisionError):
            continue
        said = float(m["rhs"].replace(",", ""))
        want *= 100 if m["pct"] else 1
        slack = 0.5 * 10 ** -_digits(m["rhs"])
        if "." in m["lhs"]:
            slack = max(slack, 0.005 * abs(want))
        if abs(want - said) > slack + 1e-9:
            out.append(f"'{' '.join(m[0].split())}' does not work out: the sum is {want:.6g}.")
    return out


def _change_errors(text):
    """'reduced from 120 kg to 90 kg, a 30% cut' -> a message. Only a sentence with one 'from A to B', one percent and
    a change word before the 'from', where the percent is the size of that change: right next to the pair, as in
    'reduced X by 25% from ...' or '..., a 25% reduction' (so 'which improved accuracy by 12%' is left alone). The
    direction is not judged: a mesh 'density' goes up when the size goes down. A stated percent may be off by half a
    point (rounding)."""
    out = []
    for s in re.split(r"(?<=[.;!?])\s+|\n+", text):
        pairs, pct = list(_FROM_TO.finditer(s)), list(re.finditer(rf"({_N})\s*%", s))
        if len(pairs) != 1 or len(pct) != 1:
            continue
        m, p = pairs[0], pct[0]
        a, b = (float(x.replace(",", "")) for x in m.groups())
        if a == 0 or (1900 <= a <= 2100 and 1900 <= b <= 2100) or not _CHANGE.search(
                " ".join(s[:m.start()].split()[-7:])):  # a range of years, or no change word: not a change
            continue
        if p.end() <= m.start():
            attached = not s[p.end():m.start()].strip()
        else:
            gap = s[m.end():p.start()]
            attached = len(gap) <= 30 and not _CHANGE.search(gap) and bool(_PCT_NOUN.match(s[p.end():].lstrip()))
        real = abs(b - a) / a * 100
        if attached and abs(real - float(p[1].replace(",", ""))) > max(0.5 * 10 ** -_digits(p[1]), 0.5):
            out.append(f"From {m[1]} to {m[2]} is a {real:.1f}% change, but the text says {p[1]}%.")
    return out


def calc_findings(texts):
    """D-CALC: an equation or a percent change in the text that does not work out (see _equation_errors)."""
    return _sections(texts, "D-CALC", lambda t: _equation_errors(t) + _change_errors(t))


# Compare common engineering quantities in context. Unknown units retain the existing token check.
_QUANTITY = re.compile(r"(?<![\w.])([+-]?\d+(?:,\d{3})*(?:\.\d+)?)\s*"
                       r"(MPa|kPa|GPa|Pa|kN|N|mm|cm|m|kg|kW|W|V|A|Hz|rpm|%|°C)(?![\w/²³])")
_NOUN = re.compile(r"\b(?:load|force|pressure|stress|strain|length|width|height|depth|diameter|radius|mass|"
                   r"weight|speed|voltage|power|temperature|frequency|displacement|thickness|torque)\b", re.I)


def _quantity_spans(text):
    offset = 0
    for boundary in re.finditer(r"(?<=[.!?])\s+|[;\n]|\Z", text):
        previous = offset
        for number in _QUANTITY.finditer(text, offset, boundary.start()):
            names = _NOUN.findall(text[previous:number.start()])
            previous = number.end()
            yield (names[-1].lower() if names else "", number[1].replace(",", "").lstrip("+"), number[2]), number.span(1)
        offset = boundary.end()


def _quantities(text):
    return (entry for entry, _ in _quantity_spans(text))


def mask_supported_quantities(text, evidence):
    """Mask numbers only when their engineering subject, signed value and unit occur together in evidence."""
    known = set(_quantities(evidence))
    spans = [(start, end) for entry, (start, end) in _quantity_spans(text) if entry[0] and entry in known]
    for start, end in reversed(spans):
        text = text[:start] + " " * (end - start) + text[end:]
    return text


def quantity_findings(texts, source):
    known = set(_quantities(source))
    subjects = {name for name, _, _ in known if name}
    pairs = {(value, unit) for _, value, unit in known}  # the subject is the nearest noun, so it can be misread
    return _sections(texts, "D-QUANTITY", lambda text: [
        f"Check {name} of {value} {unit}: the evidence does not match this quantity and unit."
        for name, value, unit in dict.fromkeys(_quantities(rules._FIGURE.sub("", text)))
        if name in subjects and (name, value, unit) not in known and (value, unit) not in pairs])


# ---------- figures ----------

_REF = re.compile(r"\bFig(?:ure)?s?\.?\s*(\d+)", re.I)


def figure_findings(texts):
    """D-FIG: the text points at a figure number that has no slot in this Career Episode."""
    slots = {int(m.group(1)) for t in texts.values() for m in rules._FIGURE.finditer(t)}

    def refs(text):
        bad = sorted({int(n) for n in _REF.findall(rules._CAPTION.sub(" ", rules._FIGURE.sub(" ", text)))} - slots)
        return [f"The text refers to Figure {', '.join(map(str, bad))}, which has no figure slot in this Career "
                "Episode. Add the slot or remove the reference."] if bad else []

    return _sections(texts, "D-FIG", refs)


def _flat(s):
    return re.sub(r"[\W_]+", "", s).lower()


def clean_sources(text, own_files):
    """A figure slot may point only to a file the client gave. Any other 'Source:' (a file the model made up) becomes
    the plain 'to be chosen' one, so no slot names a file that does not exist. Code only, no fact is touched."""
    names = [_flat(x) for f in own_files for x in (f, f.rsplit(".", 1)[0]) if len(_flat(x)) >= 3]

    def fix(m):
        alt, src = figures.split_slot(m.group(2))
        if not src or "to be chosen" in src.lower() or any(n in _flat(src) for n in names):
            return m.group(0)
        return f"[FIGURE {m.group(1)}: {alt}. Source: the client's own file, to be chosen]"

    return rules._FIGURE.sub(fix, text)


def fix_figure_sources(case_id, ce_no, own_files, only=None):
    """clean_sources on the saved sections of one CE."""
    for k in rules.KEYS if only is None else only:
        text = outline.load_text(case_id, ce_no, k)
        new = clean_sources(text, own_files)
        if new != text:
            outline.save_text(case_id, ce_no, k, new)


# ---------- citations ----------

_WHO = r"[A-Z][A-Za-z'\-]+(?:\s+(?:and\s+[A-Z][A-Za-z'\-]+|et al\.))?"
_CITE = re.compile(rf"\b({_WHO})\s*\(((?:19|20)\d{{2}}|n\.d\.)\)|\(({_WHO}),\s*((?:19|20)\d{{2}})\)")


def _cited(text):
    """{(first author, year)} for the 'Smith (2019)', 'Smith and Doe (2019)', '(Smith et al., 2019)' citations in text.
    shortcut: a capitalised word before '(year)' counts, so 'Eurocode (2004)' would be read as a citation."""
    return {((a or c).split()[0].lower(), b or d) for a, b, c, d in _CITE.findall(text)}


def citation_findings(texts, cites):
    """D-CITE: an author-year citation that is not one of the verified sources (cites = ['Smith (2019)', ...])."""
    ok = _cited(" ".join(cites))
    return _sections(texts, "D-CITE", lambda t: [
        f"Citation not in the verified sources: {a.title()} ({y}). Add and verify the source, or remove it."
        for a, y in sorted(_cited(t) - ok)])


# ---------- duration (Fact Sheet) ----------

_MY = re.compile(rf"\b({rules._MONTH})\w*\.?\s+(?:\d{{1,2}}(?:st|nd|rd|th)?,?\s+)?((?:19|20)\d{{2}})", re.I)
_MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()


def duration_findings(fields):
    """D-DUR: start and end month in the duration do not match the 'about N months' next to them, or the end comes
    first. Months apart or one more is fine, and so is one less or two more (the client says 'about')."""
    d = fields.get("duration") or ""
    pts = [(int(y), _MONTHS.index(mo[:3].lower())) for mo, y in _MY.findall(d)]
    if len(pts) < 2:
        return []
    span = (pts[-1][0] - pts[0][0]) * 12 + pts[-1][1] - pts[0][1]
    said = re.search(r"(\d+(?:\.\d+)?)\s*(month|year)s?", d, re.I)
    n = float(said[1]) * (12 if said[2].lower() == "year" else 1) if said else None
    if span < 0:
        msg = f"The duration '{d}' ends before it starts."
    elif n is None or span - 1 <= n <= span + 2:
        return []
    else:
        msg = f"The duration '{d}' says {said[0]}, but the two dates are {span} to {span + 1} months apart."
    return [_finding("D-DUR", "intro", msg + " Check it with the client.")]


# ---------- second reader (model) ----------

SYSTEM = (
    "You are a strict fact checker for one Engineers Australia Career Episode draft. The MATERIAL is the only source of "
    "facts. It holds the Fact Sheet and, when present, the client's ORIGINAL EVIDENCE (their own words from this "
    "project's files): a sentence that either one states is backed; if the two disagree, list the sentence. "
    "OCR marked unverified does not back a sentence unless confirmed by the applicant or native evidence. "
    "List every sentence of the draft that states something the MATERIAL does not say, or that contradicts it: "
    "a number, a result of a calculation, a name, a tool, a standard, a date, a cause, a result, a decision, a person "
    "or an event. Work out any arithmetic yourself. Do not list: [MISSING] blanks, [FIGURE] slots, plain wording, "
    "general engineering knowledge that any engineer has, a sentence that only restates the MATERIAL in other "
    "words, or a sentence that states one of the ENGINEERING REASONING lines in the MATERIAL (those are already "
    "checked). List a sentence only when you can name the exact thing it adds or changes; if you are unsure, leave "
    "it out. For each one give the section key, the sentence copied exactly as written in the draft, and one short "
    "plain reason. If every sentence is supported, return an empty list. Never rewrite the draft."
)
SCHEMA = {"type": "object", "required": ["claims"], "properties": {"claims": {"type": "array", "items": {
    "type": "object", "required": ["section", "sentence", "reason"],
    "properties": {"section": {"type": "string"}, "sentence": {"type": "string"}, "reason": {"type": "string"}}}}}}


def _ws(s):
    return " ".join(str(s).split())


def audit(case_id, ce_no, material, texts):
    """Second, independent reading of one drafted CE: the model sees the MATERIAL (Fact Sheet, answers, profile hints,
    verified sources, own file names) and the 12 sections, and names the sentences the MATERIAL does not back. A
    sentence is kept only when it is really in that section, so the model cannot flag text that is not there. Saved in
    kv claims:<ce_no>; offline gives none. A failed call keeps what was saved: the draft is never lost to this check.
    -> [{"section", "sentence", "reason"}]."""
    body = "\n\n".join(f"[{k}]\n{t}" for k, t in texts.items() if t.strip())
    if not body:
        return []
    prompt = (f"MATERIAL:\n{material}\n\nDRAFT TO CHECK:\n{body}\n\n"
              'Return JSON: {"claims": [{"section": "<section key>", "sentence": "...", "reason": "..."}]}')
    try:
        out = llm.call(STEP, prompt, system=SYSTEM, schema=SCHEMA, case_id=case_id, temperature=0,
                       mock=lambda: {"claims": []})
        got = out.get("claims") if isinstance(out, dict) else None
    except Exception:
        got = None
    if not isinstance(got, list):
        return db.kv_get(case_id, f"claims:{ce_no}") or []
    keep, seen = [], set()
    for c in got:
        key, s = (c.get("section"), _ws(c.get("sentence") or "")) if isinstance(c, dict) else (None, "")
        if key in texts and len(s) >= 12 and "[MISSING" not in s and "[FIGURE" not in s and s in _ws(texts[key]) \
                and (key, s) not in seen:
            seen.add((key, s))
            keep.append({"section": key, "sentence": s, "reason": _ws(c.get("reason") or "")[:160]})
    db.kv_set(case_id, f"claims:{ce_no}", keep)
    return keep


def audit_findings(case_id, ce_no, texts):
    """D-CLAIM: the saved audit sentences that are still in the text."""
    out = []
    for c in db.kv_get(case_id, f"claims:{ce_no}") or []:
        if c["sentence"] in _ws(texts.get(c["section"], "")):
            out.append(_finding("D-CLAIM", c["section"], f"Not backed by the Fact Sheet: \"{c['sentence'][:110]}\""
                                + (f" ({c['reason']})" if c["reason"] else "")))
    return out


def findings(case_id, ce_no, fields, texts, cites):
    """Every check above for one CE. No model call (the audit result is read from what draft_ce saved)."""
    return (duration_findings(fields) + calc_findings(texts) + figure_findings(texts)
            + citation_findings(texts, cites) + audit_findings(case_id, ce_no, texts))
