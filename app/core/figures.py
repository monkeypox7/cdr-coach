"""Put the client's OWN pictures into the figure slots of a draft (CLAUDE.md boundary: nothing is made, redrawn or edited).

A slot "[FIGURE n: what it shows. Source: file]" gets a picture only when one of the client's own project files holds a
picture with clear evidence for it: at least 2 distinctive words shared by the slot text and the picture's own caption,
alt text, nearby text or file name (the Source file name only breaks a tie). Text evidence also SHORTLISTS pictures: in
live mode the model looks at the shortlist (one cheap call per open slot) and may answer none; it never guesses, and any
error or offline mode places nothing. No clear match, the slot stays a visible blank. Nothing is made, redrawn or edited:
the model sees a small copy, the CE gets the client's original bytes. place() saves the match, the Word export and the
review flags read it, so reading the files happens once per draft. One client picture goes into at most ONE CE of a
client (a picture matched in 2 or 3 CEs stays where it matched best, see settle).
"""
import base64
import functools
import io
import re
from pathlib import Path

from docx import Document
from docx.image.image import Image
from docx.oxml.ns import qn
from pypdf import PdfReader

from . import db, extract, llm, outline, projects, rules

CES = (1, 2, 3)
PICTURES = {".png", ".jpg", ".jpeg", ".gif", ".bmp"}  # what Word can place
MIN_BYTES = 8000  # smaller is a logo, an icon or a line, not a figure
MAX_SHORT = 8  # pictures the model sees for one slot
TEXT_TOP = 3  # of those: the best text matches (the rest is the file the slot's Source names)
MAX_SIDE = 512  # longest side, in pixels, of a picture as the model sees it
STEP = "figure_pick"
# Words that name the KIND of picture (chart, plot, photo) say nothing about its subject, so they are no evidence.
_STOP = {"figure", "shows", "showing", "show", "source", "client", "clients", "file", "files", "image", "images",
         "must", "chosen", "from", "with", "that", "this", "which", "what", "your", "their", "into", "used", "using",
         "made", "have", "been", "will", "than", "other", "people", "project",
         "chart", "charts", "diagram", "diagrams", "graph", "graphs", "drawing", "drawings", "picture", "pictures",
         "screenshot", "screenshots", "plot", "plots", "photo", "photos", "photograph", "photographs",
         "illustration", "illustrations", "sketch", "sketches", "render", "renders", "rendering"}
_ASK = ("A figure slot in a Career Episode asks for this picture: \"{alt}\"\n"
        "The {n} pictures above are the applicant's own, numbered 1 to {n} in the order sent. Which one clearly shows "
        "what the slot describes? Answer with its number, or 0 if none does. Answer 0 unless a picture clearly is that "
        "kind of figure: an organisational chart slot needs an actual chart of people, roles or boxes, not a plot, a "
        "table, a photo or a screenshot. Never guess; no picture is better than a wrong one.")
_SCHEMA = {"type": "object", "required": ["picture"], "properties": {"picture": {"type": "integer"}}}
_CAPTION = re.compile(r"^\s*(?:fig(?:ure)?|plate|photo|diagram)\b.*$", re.I | re.M)


def _words(text):
    return {w for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in _STOP}


def split_slot(note):
    """'what it shows. Source: file' -> ('what it shows', 'file')."""
    parts = re.split(r"\bSource\s*:", note, maxsplit=1, flags=re.I)
    return parts[0].strip().rstrip("."), (parts[1].strip() if len(parts) > 1 else "")


def _shared(alt, images):
    """Distinctive words shared by the slot text and each picture's evidence. images = [(file_name, evidence_text)]."""
    want = _words(alt)
    return [len(want & _words(ev)) for _, ev in images]


def _scores(alt, source, images):
    """Saved score of each picture = shared words + 1 when the slot's Source names the file (used by settle)."""
    return [n + (1 if source and name.lower() in source.lower() else 0)
            for n, (name, _) in zip(_shared(alt, images), images)]


def pick(alt, source, images):
    """Index of the one picture with clear text evidence for a slot, else None. Needs 2 shared distinctive words and a
    single winner; the Source file name is never one of the 2, it only breaks a tie. Weak or tied: the slot stays open."""
    keys = list(zip(_shared(alt, images), _scores(alt, source, images)))
    ok = [k for k in keys if k[0] >= 2]
    return keys.index(max(ok)) if ok and ok.count(max(ok)) == 1 else None


def _scan(path):
    """[(evidence text, loader)] for the pictures in one file; loader() -> (bytes, ".ext"). Unreadable file: [].
    Opening a Word file or PDF is slow and the page asks again on every redraw, so the answer is kept until the file changes."""
    try:
        st = Path(path).stat()
    except OSError:
        return []
    return _scan_file(str(path), st.st_mtime_ns, st.st_size)


@functools.lru_cache(maxsize=6)
def _scan_file(path, mtime, size):  # mtime and size only key the cache: a changed file is read again
    p, ext = Path(path), Path(path).suffix.lower()
    stem = re.sub(r"[_-]+", " ", p.stem)
    try:
        if ext in PICTURES:
            return [(stem, lambda: (p.read_bytes(), ext))]
        if ext == ".docx":
            doc, out = Document(str(p)), []
            paras = doc.paragraphs
            for i, par in enumerate(paras):
                near = " ".join(x.text[:250] for x in paras[max(0, i - 1):i + 2])
                alt = " ".join(par._p.xpath(".//wp:docPr/@descr"))
                for blip in par._p.xpath(".//a:blip"):
                    part = doc.part.related_parts[blip.get(qn("r:embed"))]
                    out.append((f"{stem} {alt} {near}", lambda part=part: (part.blob, "." + part.partname.ext.lower())))
            return out
        if ext == ".pptx":  # the pictures on the slides, with the slide's own words as evidence
            return [(f"{stem} {ev}", lambda part=part, e=e: (extract.part_bytes(p, part), e))
                    for ev, part, e in extract.pptx_pictures(p)]
        if ext == ".pdf":
            out = []
            for page in PdfReader(str(p)).pages:
                caps = " ".join(_CAPTION.findall(page.extract_text() or ""))
                for i in range(len(page.images)):
                    out.append((f"{stem} {caps}", lambda page=page, i=i: (page.images[i].data,
                                                                         Path(page.images[i].name).suffix.lower())))
            return out
    except Exception:  # a file the app cannot open simply gives no picture
        pass
    return []


def _load(loader):
    """(bytes, ext) when the picture is big enough and Word can place it, else None."""
    try:
        data, ext = loader()
        Image.from_blob(data)
    except Exception:
        return None
    return (data, ext) if ext in PICTURES and len(data) >= MIN_BYTES else None


def _key(info):
    return info["path"], info["index"]  # which picture of which file


def _small(data, ext):
    """(bytes, mime) of a picture as the MODEL sees it: longest side at most MAX_SIDE, white behind transparency. The CE
    always gets the original bytes. shortcut: no Pillow or an unreadable format sends the original, a gif or bmp then
    fails at the model and the slot stays open."""
    try:
        from PIL import Image as Pic
        im = Pic.open(io.BytesIO(data))
        im.thumbnail((MAX_SIDE, MAX_SIDE))
        im = Pic.alpha_composite(Pic.new("RGBA", im.size, "white"), im.convert("RGBA")).convert("RGB")
        buf = io.BytesIO()
        im.save(buf, "PNG")
        return buf.getvalue(), "image/png"
    except Exception:
        return data, "image/" + ("jpeg" if ext in (".jpg", ".jpeg") else ext[1:])


def _shortlist(alt, src, free, found):
    """[(index into found, bytes, ext)] the model may look at for one slot, MAX_SHORT at most: the TEXT_TOP best text
    matches (1+ shared word), then every picture of the file the slot's Source names. Small or unreadable ones are left out."""
    want = _words(alt)
    shared = {x: len(want & _words(found[x][3])) for x in free}
    best = sorted((x for x in free if shared[x]), key=lambda x: -shared[x])[:TEXT_TOP]
    named = [x for x in free if src and found[x][0].lower() in src.lower()]
    out = []
    for x in dict.fromkeys(best + named):
        got = _load(found[x][4])
        if got:
            out.append((x, *got))
    return out[:MAX_SHORT]


def _vision(case_id, alt, src, free, found, old, new, ask):
    """Index into found of the picture the model says clearly shows the slot, else None. One cheap call for the shortlist,
    skipped when the same slot and pictures were judged before (old); every verdict goes into new. A model error raises.
    ask=False: only a saved verdict can answer. The model route is the cheap one even with 7-8 pictures (tier is forced)."""
    short = _shortlist(alt, src, free, found)
    if not short:
        return None
    alt = alt[:300]
    fp = llm.fingerprint(llm.models()["cheap"], MAX_SIDE, _ASK, alt, *(d for _, d, _ in short))
    if fp in old:
        v = old[fp]
    elif not ask:
        return None
    else:
        out = llm.call(STEP, _ASK.format(alt=alt, n=len(short)), schema=_SCHEMA, tier="cheap", temperature=0,
                       files=[_small(d, e) for _, d, e in short], case_id=case_id)
        n = out.get("picture") if isinstance(out, dict) else None
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n <= len(short):
            return None  # not a usable answer: nothing placed, nothing saved
        v = [found[short[n - 1][0]][1], found[short[n - 1][0]][2]] if n else None  # [path, index] or None = none
    new[fp] = v
    return next((x for x in free if v and [found[x][1], found[x][2]] == v), None)


def place(case_id, ce_no, skip_held=True):
    """Match the figure slots of one CE to pictures in the client's own project files and save the result.
    A text winner (see pick) is placed; an open slot goes to the model in live mode (see _vision), offline it stays open.
    skip_held: a picture another CE already holds is not taken (a single re-draft). generate_all passes False, the 3 CEs
    run side by side and settle() decides afterwards.
    -> {n: {"file": file name, "path": str, "index": int, "alt": str, "score": int, "by": "text"|"vision"}} for the slots
    that got a picture. The model's verdicts are kept in kv figures_vision:<ce> (fingerprint -> [path, index] or None)."""
    project = projects.for_ce(case_id, ce_no)
    own = {e.get("file_id") for e in (project or {}).get("evidence", [])}
    elsewhere = {e.get("file_id") for p in projects.load(case_id) if project and p["id"] != project["id"]
                 for e in p.get("evidence", [])}
    sure = own - elsewhere  # only a file that is evidence of THIS project alone: an unassigned or shared file is never placed by itself
    found = [(f["filename"], f["path"], i, ev, load)
             for f in db.list_files(case_id, "project") if f["id"] in sure
             for i, (ev, load) in enumerate(_scan(f["path"]))]
    text = "\n\n".join(outline.load_text(case_id, ce_no, k) for k in rules.KEYS)
    taken = {_key(v) for n in CES if n != ce_no and skip_held for v in placements(case_id, n).values()}
    used, out = {x for x in range(len(found)) if found[x][1:3] in taken}, {}
    live = llm.is_live()
    old, new, ask = db.kv_get(case_id, f"figures_vision:{ce_no}") or {}, {}, live
    for m in rules._FIGURE.finditer(text):
        alt, src = split_slot(m.group(2))
        free = [x for x in range(len(found)) if x not in used]
        imgs = [(found[x][0], found[x][3]) for x in free]
        j = pick(alt, src, imgs)
        x, by = (free[j], "text") if j is not None and _load(found[free[j]][4]) else (None, "vision")
        if x is None and live:
            try:
                x = _vision(case_id, alt, src, free, found, old, new, ask)
            except Exception:  # a model error or timeout: this slot stays open, the rest of the draft does not ask again
                x, ask, new = None, False, {**old, **new}
        if x is not None:
            used.add(x)
            out[int(m.group(1))] = {"file": found[x][0], "path": found[x][1], "index": found[x][2], "alt": alt,
                                    "score": _scores(alt, src, imgs)[free.index(x)], "by": by}
    db.kv_set(case_id, f"figures:{ce_no}", out)
    if live:  # an offline draft keeps what the model said before
        db.kv_set(case_id, f"figures_vision:{ce_no}", new)
    return out


def settle(case_id):
    """One client picture in at most ONE CE: where it matched best (higher score; a tie goes to the lowest CE number).
    The other CEs lose it and keep an open slot. Run once after the 3 CEs were placed side by side. Safe to repeat."""
    held = {n: placements(case_id, n) for n in CES}
    best = {}
    for n in CES:
        for v in held[n].values():
            if _key(v) not in best or v.get("score", 0) > best[_key(v)][0]:  # strictly higher: a tie stays with the lower CE
                best[_key(v)] = (v.get("score", 0), n)
    for n in CES:
        keep = {k: v for k, v in held[n].items() if best[_key(v)][1] == n}
        if keep != held[n]:
            db.kv_set(case_id, f"figures:{n}", keep)


def placements(case_id, ce_no):
    """{n: {"file", "path", "index", "alt", "score"}} saved by place(); {} when none was placed."""
    return {int(n): v for n, v in (db.kv_get(case_id, f"figures:{ce_no}") or {}).items()}


def picture(info):
    """(bytes, ".ext") of a placed picture, read again from the client's own file; None if the file changed."""
    try:
        return _load(_scan(info["path"])[info["index"]][1])
    except (IndexError, KeyError, OSError):
        return None


def placed(case_id, ce_no):
    """For the UI: {n: {"name": client file name, "uri": data URI of the picture}} for slots that got a picture."""
    out = {}
    for n, info in placements(case_id, ce_no).items():
        got = picture(info)
        if got:
            mime = "jpeg" if got[1] in (".jpg", ".jpeg") else got[1][1:]
            out[n] = {"name": info["file"], "uri": f"data:image/{mime};base64,{base64.b64encode(got[0]).decode()}"}
    return out
