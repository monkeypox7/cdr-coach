"""Deterministic CE rule checker (docs/CE-RULES.md). Pure functions: no Streamlit, no LLM, no database.
Tense and person checks are heuristics, so they only warn. Rules that need judgement are listed in LLM_RULES."""
import re
from dataclasses import dataclass

from . import templates
from .templates import LINE_WORDS, OPTIONAL, PEA_PARTS, SECTION_RULES, SECTIONS

KEYS = [s["key"] for s in SECTIONS]
_LABEL = {s["key"]: s["label"] for s in SECTIONS}
_PREFIX = {"intro": "INT", "background": "BG", "objectives": "OBJ", "nature_of_work": "NOW", "org_chart": "ORG",
           "duties": "DUT", "pea": "PEA", "problems": "PRB", "creative": "CRE", "team": "TEAM", "codes": "COD",
           "summary": "SUM"}
_DESIGN = ("nature_of_work", "duties", "pea", "problems", "creative")  # where G6 (no software versions) applies
_HEADED = ("pea", "problems")  # short one-line blocks here are headings, not paragraphs


def __getattr__(name):
    """G3 settings follow the active rule profile (templates.TOTAL): rules.COUNTED, rules.WORDS_MIN, rules.WORDS_MAX."""
    t = templates.TOTAL
    if name in ("COUNTED", "WORDS_MIN", "WORDS_MAX"):
        return {"COUNTED": t["keys"], "WORDS_MIN": t["min"], "WORDS_MAX": t["max"]}[name]
    raise AttributeError(name)

# Rules that need judgement: (rule_id, section_key or None for the whole CE, description). Used by the feedback step.
LLM_RULES = [
    ("G4", None, "First person singular throughout, and the applicant's own role is clear in every section."),
    ("BG-LLM", "background", "Paragraph 1 explains the topic basics in present tense. Paragraph 2 lists the works "
                             "done in sequential order, in past tense and passive voice."),
    ("NOW-LLM", "nature_of_work", "First person, past tense. States the working area, such as design, analysis, "
                                  "reports and gathering resources."),
    ("PEA-LLM", "pea", "Covers the five PEA parts in order: literature review; parameter or resource selection; "
                       "design, calculation or experimental setup; simulation or testing; results and conclusion."),
    ("PRB-LLM", "problems", "Each problem follows the order: problem, influence, cause, research, implementation, "
                            "results."),
    ("CRE-LLM", "creative", "Built from one of the solutions, without mentioning the problem."),
    ("TEAM-LLM", "team", "Covers tasks, assigning, methodology, guiding and supervising, meetings, coordination "
                         "and reports."),
    ("SUM-LLM", "summary", "Paragraph 1 gives the conclusions in third person. Paragraph 2 gives personal growth "
                           "in first person."),
]


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str  # error | warn | info
    section: str | None
    message: str


# ---------- text helpers ----------

_FIGURE = re.compile(r"\[FIGURE\s+(\d+)\s*:\s*([^\]]*)\]", re.I)
_MISSING = re.compile(r"\[MISSING:[^\]]*\]", re.I)
_FIG_LINE = re.compile(r"\s*(?:\[FIGURE\s+\d+\s*:[^\]]*\]|Fig(?:ure)?\.?\s*\d+\s*[:.\-].*)\s*", re.I)
_CAPTION = re.compile(r"^\s*Fig(?:ure)?\.?\s*\d+\s*[:.\-].*$", re.I | re.M)
_BULLET = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s*")


def count_words(text):
    return len(text.split())


def prose_words(text):
    """Words the applicant wrote: figure slots and [MISSING] blanks are not prose, so they never fill a word count."""
    return count_words(re.sub(r"\[(?:FIGURE|MISSING)\b[^\]]*\]", " ", text))


def paragraphs(text):
    """Blocks separated by blank lines, stripped, empty ones dropped."""
    return [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]


def figure_slots(text):
    """The '[FIGURE n: ...]' markers in text, in order."""
    return [m.group(0) for m in _FIGURE.finditer(text)]


def number_paragraphs(sections):
    """[(no, section_key, paragraph)]: one continuous count over all sections in template order."""
    out = []
    for key in KEYS:
        for p in paragraphs(sections.get(key) or ""):
            out.append((len(out) + 1, key, p))
    return out


def _is_figure_block(p):
    return count_words(p) <= 40 and all(_FIG_LINE.fullmatch(ln) for ln in p.splitlines() if ln.strip())


def _body(key, text):
    """Paragraphs that count as writing: no figure-slot/caption blocks, no short heading lines in PEA/problems."""
    paras = [p for p in paragraphs(text) if not _is_figure_block(p)]
    if key in _HEADED:
        paras = [p for p in paras if "\n" in p or count_words(p) > 8]
    return paras


def _items(text):
    """Non-empty lines with bullet or number marks removed (objectives, duties)."""
    lines = (_BULLET.sub("", ln).strip() for ln in text.splitlines())
    return [ln for ln in lines if ln and not _FIG_LINE.fullmatch(ln)]


def _nums(idx):
    return ("Paragraph " if len(idx) == 1 else "Paragraphs ") + ", ".join(map(str, idx))


# ---------- person / tense heuristics (warn only) ----------

_I = re.compile(r"\b(?:I|(?i:my|me|myself))\b")  # "My role was ..." counts; a capital I alone is the pronoun
_WE = re.compile(r"\b(?:we|our|ourselves)\b", re.I)
_NOW_WORDS = {"is", "are", "am", "has", "have", "can", "does", "do", "will", "shall"}
_PAST_WORDS = {"was", "were", "had", "did", "made", "built", "ran", "took", "wrote", "found", "got", "gave", "went",
               "saw", "began", "chose", "drew", "held", "kept", "led", "met", "sent", "thought", "understood", "taught"}
_NOT_PAST = {"need", "speed", "feed", "seed", "shed", "weed", "reed", "hundred", "indeed", "proceed", "exceed",
             "succeed", "embed", "breed", "bleed"}
_IS_PASSIVE = re.compile(r"\b(?:is|are|am)\s+\w+ed\b")  # "is used" is present tense, not a past verb
_PASSIVE = re.compile(r"\b(?:was|were|been)\s+(?:\w+ly\s+)?(?:\w+ed|\w+en|built|made|done|run|set|put|shown|found|held|"
                      r"drawn|taken|given|chosen|written|used)\b", re.I)


def _tense_counts(text):
    words = re.findall(r"[a-z]+", _IS_PASSIVE.sub(" is ", text.lower()))
    past = sum(w in _PAST_WORDS or (len(w) > 3 and w.endswith("ed") and w not in _NOT_PAST) for w in words)
    return past, sum(w in _NOW_WORDS for w in words)


def _is_to(item):
    return re.match(r"To\b", item) is not None


def _past_start(item):
    w = (item.split() or [""])[0].lower().strip(",.;:")
    return w in _PAST_WORDS or (len(w) > 3 and w.endswith("ed") and w not in _NOT_PAST)


_STEM = re.compile(r"[a-z0-9]+")


def stems(s):
    """Words of s cut to 5 letters (designed = design), without 1-2 letter words: a fact is 'in' a text when it is
    reworded, not only when it is copied."""
    return {w[:5] for w in _STEM.findall(s.lower()) if len(w) > 2 or (w.isdigit() and len(w) > 1)}


def _sentences(text):
    return len([s for s in re.split(r"[.!?]+(?:\s+|$)", text) if s.strip()])


def _style(para, r):
    """(rule suffix, message) pairs for one paragraph."""
    out, person, tense = [], r.get("person"), r.get("tense")
    if person == "first":
        if not _I.search(para):
            out.append(("PERSON", "no first person singular (I, my); write your own role as 'I'."))
        if _WE.search(para):
            out.append(("PERSON", "uses 'we' or 'our'; write 'I' for your own work."))
    elif person == "third" and (_I.search(para) or _WE.search(para)):
        out.append(("PERSON", "write in third person (no I, my, we)."))
    if tense:
        past, now = _tense_counts(para)
        same, other = (past, now) if tense == "past" else (now, past)
        if not (same and same >= other):
            out.append(("TENSE", f"write in {tense} tense."))
    if r.get("passive") and not _PASSIVE.search(para):
        out.append(("PASSIVE", "write in passive voice (for example 'the model was designed')."))
    n = count_words(para)
    if "min_lines" in r and n < r["min_lines"] * LINE_WORDS:
        out.append(("LINES", f"has {n} words; needs at least {r['min_lines']} lines "
                             f"(about {r['min_lines'] * LINE_WORDS} words)."))
    if "min_sentences" in r and _sentences(para) < r["min_sentences"]:
        out.append(("SENT", f"needs at least {r['min_sentences']} sentences."))
    return out


def _para_rule(rule, i):
    r = {k: rule[k] for k in ("person", "tense") if k in rule}
    per = rule.get("per_paragraph", [])
    if i < len(per):
        r.update(per[i])
    return r


# ---------- section-specific detectors ----------

_TEAM = re.compile(r"\b(?:solo|sole|alone|individual(?:ly)?|independent(?:ly)?|myself|team|group)\b", re.I)
_DURATION = re.compile(r"\b\d+\s*(?:days?|weeks?|months?|years?|semesters?)\b|\b(?:19|20)\d{2}\b", re.I)
_CODE = re.compile(r"\b(AS/NZS|ISO/IEC|ISO|IEC|IEEE|IS|BS|EN|ASTM|ANSI|DIN|AS|NZS|NBC|IRC|ACI|AISC|ASME|NFPA|API|"
                   r"AASHTO|NEC|JIS|CSA|SANS|NEA|Eurocode)\s?[:-]?\s?[A-Z]?(\d{2,})")


def _codes(text):
    return {m.group(1) + m.group(2) for m in _CODE.finditer(text)}


_NUM = re.compile(r"\d+(?:\.\d+)?")


def nums(text):
    return _NUM.findall(re.sub(r"(?<=\d),(?=\d{3})", "", text))  # 1,200 -> 1200


# ---------- per-section check ----------

def check_section(key, text):
    if key not in _LABEL:
        return [Finding("G5", "warn", key, f"Unknown section '{key}'.")]
    label = _LABEL[key]
    if not text.strip():
        if key in OPTIONAL:
            return []
        return [Finding("G5", "error", key, f"{label} is empty.")]
    out = [Finding("M1", "error", key, f"{label} has an unfilled blank: {m.group(0)}")
           for m in _MISSING.finditer(text)]

    def add(suffix, severity, message):
        out.append(Finding(f"{_PREFIX[key]}-{suffix}", severity, key, message))

    rule, paras = SECTION_RULES.get(key, {}), _body(key, text)
    lo, hi, n = rule.get("min_paragraphs"), rule.get("max_paragraphs"), len(paras)
    if (lo and n < lo) or (hi and n > hi):
        add("PARAS", "error", f"{label} has {n} paragraph(s); needs {'exactly' if lo == hi else 'at least'} {lo}.")
    if "min_words" in rule and prose_words(text) < rule["min_words"]:
        add("MINW", "error", f"{label} has {prose_words(text)} words; at least {rule['min_words']} needed.")
    if "about_words" in rule:
        words, (low, high) = prose_words(text), rule["about_words"]
        if not low <= words <= high:
            add("WORDS", "warn", f"{label} has {words} words; about {low} to {high} expected.")
    if "min_items" in rule:
        items = _items(text)
        if len(items) < rule["min_items"]:
            add("ITEMS", "error", f"{label} has {len(items)} item(s); at least {rule['min_items']} needed, "
                                  "one per line.")
        elif len(items) > rule.get("max_items", len(items)):
            add("ITEMS", "warn", f"{label} has {len(items)} item(s); the template has up to {rule['max_items']}.")
        bad = [i for i in items if not re.match(rf"{rule['item_prefix']}\b", i)
               and not _MISSING.fullmatch(i)] if "item_prefix" in rule else []  # a blank is flagged as a blank, once
        if bad:
            add("TO", "error", f"Each point must start with '{rule['item_prefix']}'. Fix: " +
                "; ".join(b[:40] for b in bad[:3]))
        if rule.get("item_start") == "to_or_past":
            real = [i for i in items if not _MISSING.fullmatch(i)]
            bad = [i for i in real if not (_is_to(i) or _past_start(i))]
            if bad:
                add("TO", "error", "Each point must start with 'To' or a past-tense verb ('Selected ...'). Fix: " +
                    "; ".join(b[:40] for b in bad[:3]))
            elif any(map(_is_to, real)) and any(map(_past_start, real)):
                add("STYLE", "warn", "Use one style for all points: every point starts with 'To', or every point "
                                     "starts with a past-tense verb.")
        if "max_item_words" in rule:
            long = [i for i in items if count_words(i) > rule["max_item_words"]]
            if long:
                add("LINE", "warn", f"Keep each point to one line (up to {rule['max_item_words']} words). Shorten: " +
                    "; ".join(b[:40] for b in long[:3]))
    if "min_codes" in rule and len(_codes(text)) < rule["min_codes"]:
        add("CODES", "warn", f"{label} names {len(_codes(text))} code(s) or standard(s) with a number; at least "
                             f"{rule['min_codes']} needed (for example IS 456, ISO 9001, BS 8110).")
    style = {}
    for i, p in enumerate(paras):
        if _MISSING.fullmatch(p):
            continue  # a paragraph that is only a blank is flagged as a blank (M1), not for its person or tense
        for suffix, msg in _style(p, _para_rule(rule, i)):
            style.setdefault((suffix, msg), []).append(i + 1)
    for (suffix, msg), idx in style.items():
        add(suffix, "warn", f"{_nums(idx)}: {msg}")
    if key == "intro":
        if not _TEAM.search(text):
            add("TEAM", "warn", "Say whether the project was solo or team work.")
        if not _DURATION.search(text):
            add("DURATION", "warn", "State the project duration (months, years or dates).")
    if key == "pea":
        low = text.lower()
        missing = [p["label"] for p in PEA_PARTS if not any(k in low for k in p["keywords"])]
        if missing:
            add("PARTS", "warn", "PEA parts not found: " + "; ".join(missing) + ". Check that each is covered.")
    return out


# ---------- whole CE ----------

_SOFTWARE = ("ANSYS|SolidWorks|AutoCAD|MATLAB|Simulink|STAAD(?:[.\\s-]?Pro)?|ETABS|SAP2000|Revit|Civil\\s?3D|"
             "Primavera|Proteus|PSCAD|ETAP|Multisim|LabVIEW|CATIA|Creo|Fusion\\s?360|Abaqus|COMSOL|HFSS|Tekla|"
             "SketchUp|PLAXIS|HEC-RAS|ArcGIS|QGIS|Vivado|Quartus|Keil|MPLAB|Altium|KiCad|PVsyst|HOMER|Python|Excel|"
             "Inventor")
_VERSION = re.compile(
    rf"\b(?:{_SOFTWARE})[\s-]*(?:(?:v|ver|version)\.?\s*\d[\w.]*|(?:19|20)\d{{2}}(?:\s*R\d)?|R\d{{4}}[ab]?|\d+(?:\.\d+)+)\b"
    r"|\bv\d+\.\d+(?:\.\d+)*\b|\bversion\s+\d+(?:\.\d+)+\b", re.I)
_MONTH = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|"
          r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)")
_DATE = re.compile(
    r"\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b|\b(?:19|20)\d{2}[/.-]\d{1,2}[/.-]\d{1,2}\b"
    rf"|\b\d{{1,2}}(?:st|nd|rd|th)?\s+{_MONTH}\.?,?\s+(?:19|20)\d{{2}}\b"
    rf"|\b{_MONTH}\.?\s+(?:\d{{1,2}}(?:st|nd|rd|th)?,?\s+)?(?:19|20)\d{{2}}\b")


def _figure_notes(text):
    return [m.group(2) for m in _FIGURE.finditer(text)] + [m.group(0) for m in _CAPTION.finditer(text)]


_GENERIC = stems("perform performed conduct conducted carry carried out analyse analyze analysed analyzed result "
                 "results project work works activity activities technical problem problems measure measures corrective "
                 "implement implemented identify identified evaluate evaluated develop developed prepare prepared "
                 "the and with for was were that this from which into using used after before then also have had has "
                 "been being their there these those would could about over under more most some such than when where")


def _consistency(known):
    """Guidelines: PEA, Duties, Problems and Summary must agree. Warnings only, no model: Duties follow the PEA in the
    same order, Creative Works comes out of a solution, the Summary states no number the PEA and Problems lack."""
    out, pea = [], known["pea"]
    if not pea.strip():
        return out
    pea_paras = [stems(p) for p in _body("pea", pea)] or [stems(pea)]
    where, lost = [], []
    for item in _items(known["duties"]):
        words = stems(item) - _GENERIC
        if not words or _MISSING.fullmatch(item):
            continue
        hits = [len(words & p) for p in pea_paras]
        if max(hits) >= min(2, len(words)):
            where.append(hits.index(max(hits)))
        else:
            lost.append(item)
    if lost:
        out.append(Finding("DUT-PEA", "warn", "duties", "Duties not found in the PEA (each duty must be explained "
                           "there): " + "; ".join(i[:40] for i in lost[:3])))
    if where != sorted(where):
        out.append(Finding("DUT-ORDER", "warn", "duties", "Duties are not in the same order as the PEA activities."))
    sol = stems(known["problems"] + " " + pea) - _GENERIC
    cre = stems(_MISSING.sub(" ", known["creative"])) - _GENERIC
    if len(cre) >= 4 and len(cre & sol) < 2:
        out.append(Finding("CRE-LINK", "warn", "creative", "Creative Works shares almost nothing with the PEA or the "
                           "solutions; take it from one of your solutions."))
    have = set(nums(pea + " " + known["problems"]))
    extra = [n for n in dict.fromkeys(nums(_MISSING.sub(" ", known["summary"]))) if n not in have]
    if extra:
        out.append(Finding("SUM-CONS", "warn", "summary", "The Summary states numbers the PEA and Problems do not: "
                           + ", ".join(extra[:5]) + ". Keep all sections consistent."))
    return out


def check_ce(sections):
    """Section checks plus G3 total words, G5 missing or unknown sections, G6 software versions, G7 dates in
    figure notes. Section order is fixed by the template (number_paragraphs and the export follow it)."""
    out = []
    for key in KEYS + [k for k in sections if k not in _LABEL]:
        out += check_section(key, sections.get(key) or "")
    known = {k: sections.get(k) or "" for k in KEYS}
    t = templates.TOTAL
    total = sum(prose_words(known[k]) for k in t["keys"])
    if not t["min"] <= total <= t["max"]:
        out.append(Finding("G3", "warn", None, t["what"].format(n=f"{total:,}", lo=f"{t['min']:,}", hi=f"{t['max']:,}")))
    if t["consistent"]:
        out += _consistency(known)
    for key in _DESIGN:
        for v in dict.fromkeys(m.group(0) for m in _VERSION.finditer(known[key])):
            out.append(Finding("G6", "error", key, f"Software version in design or analysis text: '{v}'. "
                                                   "Name the software without version or year."))
    for key, text in known.items():
        for note in _figure_notes(text):
            m = _DATE.search(note)
            if m:
                out.append(Finding("G7", "error", key, f"Date in a figure note: '{m.group(0)}'. Remove dates from "
                                                       "design and simulation figures."))
    return out


# ---------- whole case ----------

def check_case(ces, has_work_letter):
    """G1 three CEs, G5 same sections in every CE, G9 employer letter. ces = list of {section_key: text}."""
    out = []
    if len(ces) != 3:
        out.append(Finding("G1", "error", None, f"A CDR needs 3 Career Episodes; found {len(ces)}."))
    for key in KEYS:
        lacking = [i for i, ce in enumerate(ces, 1) if not (ce.get(key) or "").strip()]
        if lacking and len(lacking) < len(ces):
            out.append(Finding("G5", "warn", key, f"CE {', '.join(map(str, lacking))}: no {_LABEL[key]} text, but "
                                                  "other CEs have it. Use the same format in every CE."))
    if not has_work_letter:
        out.append(Finding("G9", "warn", None, "No employer reference letter on file. A work-based CE needs one."))
    return out
