"""CE Coach, Phase 1. A SaaS workspace with a left sidebar.
New report: three short steps (client, documents, details) and one Generate button, with a live run panel and a working Cancel.
Client reports: a list of clients; a client opens as its own page with the 3 drafts, one tab each, and downloads.
Start it with run.bat in the project folder. Look and rules: DESIGN.md, docs/BRAND.md."""
import html
import mimetypes
import re
from datetime import datetime

import streamlit as st

import data
import login
from style import AV_HUES, CSS, ICON, MARK, icon

st.set_page_config(page_title="CE Coach", page_icon=str(ICON) if ICON.exists() else None, layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
data.start()
who = login.gate()  # the sign-in form and st.stop() while nobody is signed in; '' when CE_LOGIN=off
e = html.escape

VIEWS = ["New report", "Client reports"]
PAGE = 10  # clients per page in the list
UPLOADS = {"transcript": ("Transcripts", True), "resume": ("Resume or CV", True),
           "letter": ("Reference and experience letters", False), "project": ("Supporting documents: own project files", False),
           "draft": ("My drafted CE reports (Word)", False)}
CODE_HELP = "Use a client code like PS-0011 or AD-556: letters, a dash, then numbers. Do not type the client's name."
TOKEN = re.compile(r"(\[MISSING[^\]]*\]|\[FIGURE\s*\d+\s*:[^\]]*\])", re.I)
FIG = re.compile(r"\[FIGURE\s*(\d+)\s*:\s*([^\]]*)\]", re.I)
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
TONE = {"ok": "green", "review": "rose", "blank": "lime", "stop": "orange", "now": "brand", "wait": "gray"}
STATE = {"now": ("now", "Up next"), "done": ("ok", "Done"), "wait": ("", ""), "opt": ("wait", "Optional"),
         "stop": ("stop", "Stopped"), "fail": ("review", "Failed")}
CE_HUE = {1: "brand", 2: "teal", 3: "pink"}
LEVEL = {"critical": ("review", "Critical"), "high": ("stop", "High"), "low": ("wait", "Low")}  # tone, label (rose, orange, gray)
READ = 0.4  # run progress at which the documents are read and the facts step starts
PHASES = (("Read the documents", "file-search"), ("Read the facts", "clipboard-check"), ("Write the drafts", "file-pen"))
ACT = {"generated": ("file-check", "green"), "download": ("download", "brand"), "cancelled": ("circle-stop", "orange"),
       "failed": ("circle-alert", "rose")}


# ---------- small html pieces ----------

def chip(tone, text, ic="", live=False):
    return (f'<span class="tag h-{TONE[tone]}{"" if ic else " plain"}">'
            f'{icon(ic, 14, "spin" if live else "") if ic else ""}{e(text)}</span>')


def level_tag(level):
    tone, label = LEVEL[level]
    return f'<span class="tag h-{TONE[tone]} plain">{label}</span>'


def cechip(n):
    return f'<span class="tag h-{CE_HUE[n]} plain">CE {n}</span>'


def say(text, tone="warn"):
    """A plain message. tone: warn (lime), err (rose), info (brand)."""
    ic, hue = {"warn": ("triangle-alert", "lime"), "err": ("circle-alert", "rose"), "info": ("info", "brand")}[tone]
    st.markdown(f'<div class="callout h-{hue}" role="{"alert" if tone == "err" else "status"}">{icon(ic, 18)}<span>{e(text)}</span></div>',
                unsafe_allow_html=True)


def day(iso):
    try:
        return datetime.strptime(iso[:10], "%Y-%m-%d").strftime("%d %b %Y")
    except ValueError:
        return "-"


def when(stamp):
    """'2026-12-17 14:32:10' -> '14:32' today, '16 Dec' on an earlier day."""
    try:
        t = datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return ""
    return t.strftime("%H:%M") if t.date() == datetime.now().date() else t.strftime("%d %b")


def clock(sec):
    return f"{sec // 60:02d}:{sec % 60:02d}"


def hue_no(code):
    """A stable colour slot (0 to 4) per client code, so a client is recognised at a glance."""
    return sum(map(ord, str(code))) % len(AV_HUES)


def avatar(code, big=False):
    return f'<span class="av h-{AV_HUES[hue_no(code)]}{" big" if big else ""}" aria-hidden="true">{e(str(code)[:2].upper())}</span>'


def heading(title, lede):
    st.markdown(f'<div class="head"><h1 class="title">{e(title)}</h1><p class="lede">{e(lede)}</p></div>', unsafe_allow_html=True)


def sec_head(ic, hue, title, hint, s, label=None):
    tone, text = STATE[s]
    tag = chip(tone, label or text, "check" if s == "done" else "") if tone else ""
    return (f'<div class="sh h-{hue}" data-s="{s}"><span class="sn">{icon(ic, 18, "ic-step")}{icon("check", 18, "ic-check")}</span>'
            f'<div class="st"><h2>{e(title)}</h2><p>{e(hint)}</p></div><span class="ss">{tag}</span></div>')


def empty(ic, hue, title, text):
    st.markdown(f'<div class="empty h-{hue}"><span class="ei">{icon(ic, 22)}</span><b>{e(title)}</b><p>{e(text)}</p></div>',
                unsafe_allow_html=True)


# ---------- the draft as a numbered page ----------

def inline(text, placed=None):
    """Escape a paragraph, then mark blanks (fill-in chips) and figure slots. A slot whose client image was found shows
    the image with its file name; any other slot keeps the dashed frame."""
    out, placed = [], placed or {}
    for part in TOKEN.split(text):
        m = FIG.fullmatch(part)
        if m and int(m.group(1)) in placed:
            f, what = placed[int(m.group(1))], e(m.group(2).strip())
            out.append(f'<span class="fig"><img src="{e(f["uri"])}" alt="{what}"><span class="cap"><b>Figure {m.group(1)}</b>'
                       f'<span>{e(f["name"])}</span></span></span>')
        elif m:
            what = e(m.group(2).strip() or "Add what the image shows")
            out.append(f'<span class="slot"><span class="si">{icon("image", 20)}</span><span><b>Figure {m.group(1)}</b>'
                       f'<span>{what}</span></span></span>')
        elif part[:8].upper() == "[MISSING":
            detail = part[8:].strip("[] :").strip()
            out.append(f'<mark class="miss">{icon("pencil-line", 14)}Fill in{": " + e(detail) if detail else ""}</mark>')
        else:
            out.append(e(part))
    return "".join(out)


KIND = {"paper": ("book-open", "Paper"), "standard": ("file-search", "Standard")}
FILE_KIND = {"docx": "Word file", "pdf": "PDF", "png": "Picture", "jpg": "Picture", "jpeg": "Picture", "txt": "Text file",
             "md": "Text file", "pptx": "PowerPoint file", "xlsx": "Excel file", "csv": "Table", "tsv": "Table"}


def src_tags(items):
    """Quiet little tags beside a section heading: one per reference it cites (a paper, or the standard's code). Never louder than a flag."""
    cut = lambda t, n=24: t if len(t) <= n else t[:n - 1].rstrip() + "..."  # noqa: E731
    out = "".join(f'<span class="src" title="{e(t["text"])}">{icon(KIND[t["kind"]][0], 13)}'
                  f'{e("Paper" if t["kind"] == "paper" else cut(t["text"]))}</span>' for t in items[:4])
    return out + (f'<span class="src">+{len(items) - 4}</span>' if len(items) > 4 else "")


def section_html(s, i):
    flag = chip(LEVEL[s["level"]][0], "Review required", "triangle-alert") if s["review"] else ""
    why = "".join(f'<li>{level_tag(r["level"])}<span>{e(r["reason"])}</span></li>' for r in s["reasons"])
    body = "".join(f'<p class="par"><span class="pn">{no}</span>{inline(p, s["placed"])}</p>' for no, p in s["paras"]) or \
        '<p class="none">Not drafted yet</p>'
    return (f'<section class="sec"><div class="sh2"><span class="sico h-{AV_HUES[i % len(AV_HUES)]}">{icon("file-text", 17)}</span>'
            f'<h4>{e(s["label"])}</h4>{src_tags(s["sources"])}{flag}</div>{f"<ul class=why>{why}</ul>" if why else ""}{body}</section>')


def preview(ce):
    general = "".join(f"<li>{e(g)}</li>" for g in ce["general"])
    general = f'<ul class="general">{general}</ul>' if general else ""
    lead = ""
    if ce["missing"]:
        lead = (f'<div class="callout h-lime">{icon("pencil-line", 18)}<span>Facts still missing: {e(", ".join(ce["missing"]))}. '
                'Add them in the details on the New report page and generate again.</span></div>')
    st.markdown(f'<div class="paper"><h3>{e(ce["title"])}</h3><p class="sub">Career Episode {ce["no"]}</p>{lead}'
                f'<div class="callout h-brand">{icon("shield-check", 18)}<span>{e(ce["note"])}</span></div>{general}'
                + "".join(section_html(s, i) for i, s in enumerate(ce["sections"])) + "</div>", unsafe_allow_html=True)


def ref_row(r, labels):
    word = KIND[r["kind"]]
    link = lambda href, text, ic="": (f'<a class="lnk" href="{e(href)}" target="_blank" rel="noopener noreferrer">'  # noqa: E731
                                      f'{icon(ic, 14) if ic else ""}{text}</a>')
    where = f'<small>CE {r["ce"]}' + (f', cited in {e(labels[r["section"]])}' if r["section"] in labels else "") + "</small>"
    pdf = link(r["pdf"], "PDF").replace('class="lnk"', 'class="lnk quiet"') if r["pdf"] else ""
    # a standard's link is a web search for its code, never the document, so it says Search
    return (f'<li><span class="kind">{icon(word[0], 13)}{word[1]}</span><span class="rt">{e(r["text"])}{where}</span>'
            f'<span class="acts">{link(r["visit"], "Search" if r["kind"] == "standard" else "Visit", "external-link")}{pdf}</span></li>')


def all_sources(ces):
    """The three episodes' sources together: each client file once (with where it was used), every reference with its episode."""
    files, found = {}, []
    for c in ces:
        for f in c["files"]:
            files.setdefault(f["path"], {**f, "uses": []})["uses"].append((c["no"], f["supplied"]))
        found += [{**r, "ce": c["no"]} for r in c["refs"]]
    return list(files.values()), found


def doc_html(blocks, more):
    """A Word file as a plain page: headings, paragraphs, tables. Every piece is escaped, so nothing in a file can run."""
    one = lambda t: e(t).replace("\r", "").replace("\n", "<br>")  # noqa: E731  (no blank lines inside the html block)
    parts = []
    for kind, val in blocks:
        if kind == "t":
            parts.append("<table>" + "".join("<tr>" + "".join(f"<td>{one(c)}</td>" for c in row) + "</tr>" for row in val) + "</table>")
        else:
            parts.append(f'<{"h5" if kind == "h" else "p"}>{one(val)}</{"h5" if kind == "h" else "p"}>')
    rest = '<p class="more">The rest of this file is left out here. Download it to read all of it.</p>' if more else ""
    return f'<div class="pv">{"".join(parts)}{rest}</div>'


def preview_pane(cid, f):
    """One of the client's own files, readable on the page: a picture, or the text of a Word, PDF or text file.
    Reading only. The Download button stays beside the name."""
    uses = "; ".join(f"CE {n}" + (f": {s}" if s else "") for n, s in f["uses"])
    top = st.columns([3, 1.3], vertical_alignment="center", gap="small")
    top[0].markdown(f'<div class="srcrow">{icon("file-text", 16)}<div><b>{e(f["name"])}</b><span>{e(uses)}</span></div></div>', unsafe_allow_html=True)
    top[1].download_button("Download", lambda p=f["path"]: data.file_bytes(cid, p), file_name=f["name"], key=f"srcf_{cid}",
                           mime=mimetypes.guess_type(f["name"])[0] or "application/octet-stream", on_click="ignore")
    info = data.preview(cid, f["path"])
    if info["kind"] == "image":
        st.image(info["bytes"], width="stretch")
    elif info["kind"] == "doc":
        st.markdown(doc_html(info["blocks"], info["more"]), unsafe_allow_html=True)
    elif info["kind"] == "text":
        st.code(info["text"], language=None, wrap_lines=True, height=420)
        if info["more"]:
            st.markdown('<p class="meta">Only the first part is shown. Download the file to read all of it.</p>', unsafe_allow_html=True)
    else:
        say(info["why"] + " Use Download to open it yourself.", "info")


def reading_html(notes):
    """What was read before each draft was written: how many files and how much of them, the facts no file confirmed
    (left blank), and what is still blank after every file was read. {ce no: data.reading()}; '' when there is nothing."""
    rows = ""
    for no, r in sorted(notes.items()):
        if not r:
            continue
        more = "".join(f" {t} {e(', '.join(r[k]))}." for k, t in (("unconfirmed", "Left blank, no file confirms it:"),
                                                                   ("blank", "Still blank after reading every file:")) if r[k])
        rows += f'<li>{chip("blank", f"CE {no}")}<span>{e(r["summary"])}{more}</span></li>'
    return (f'<details class="chk"><summary>{icon("file-search", 16)}<b>What was read</b></summary>'
            '<p>Every file of the client is read before a draft is written. A very long file keeps its title part and its most relevant parts.</p>'
            f'<ul>{rows}</ul></details>') if rows else ""


@st.fragment
def sources_tab(cid, files, found, labels, notes=None):
    """The Sources tab: the client's files (pick one to read it here, or download it) and the references (a link opens a new tab).
    Reference material only: nothing here is written into the Word file. It is a fragment, so picking a file redraws only this
    tab: the preview opens at once and the drafts are not rebuilt."""
    st.markdown('<p class="srchead">For reference only. None of this is added to the Word file.</p>', unsafe_allow_html=True)
    if notes:
        st.markdown(reading_html(notes), unsafe_allow_html=True)
    if files:
        st.markdown(f'<p class="srcsub">From the client\'s files<span>{len(files)}</span></p>', unsafe_allow_html=True)
        by = {f["path"]: f for f in files}
        with st.container(key="srcsplit"):  # the keyed box lets the css stack the two sides when the page is narrow
            left, right = st.columns([1, 2], gap="medium")
            with left:
                pick = st.radio("Choose a file to read", list(by), index=None, key=f"srcpick_{cid}", label_visibility="collapsed",
                                format_func=lambda p: by[p]["name"], captions=[f"{FILE_KIND.get(p.rsplit('.', 1)[-1].lower(), 'File')}, used in " + ", ".join(f"CE {n}" for n, _ in by[p]["uses"]) for p in by])
            with right:
                if pick in by:
                    preview_pane(cid, by[pick])
                else:
                    st.markdown(f'<div class="pvhint">{icon("file-search", 20)}<span>Choose a file on the left to read it here.</span></div>', unsafe_allow_html=True)
    if found:
        st.markdown(f'<p class="srcsub">References<span>{len(found)}</span></p>', unsafe_allow_html=True)
        st.markdown('<ul class="srclist">' + "".join(ref_row(r, labels) for r in found) + "</ul>", unsafe_allow_html=True)


def checks_html(checks):
    """The document check in plain words, serious items first. A note only: it never blocks Generate or changes a draft."""
    if not checks:
        return f'<p class="chk ok">{icon("circle-check", 16)}<span>Documents checked, nothing to fix.</span></p>'
    fix = sum(c["level"] == "error" for c in checks)
    count = ", ".join(x for x in (f"{fix} to fix" if fix else "", f"{len(checks) - fix} to look at" if len(checks) > fix else "") if x)
    rows = "".join(f'<li>{chip("review", "Fix") if c["level"] == "error" else chip("blank", "Look at")}<span>{e(c["message"])}</span></li>'
                   for c in checks)
    return (f'<details class="chk"{" open" if len(checks) <= 5 else ""}><summary>{icon("clipboard-check", 16)}<b>Document check</b><span>{count}</span></summary>'
            f'<p>Found while reading the documents. Nothing here stops the drafts or changes them.</p><ul>{rows}</ul></details>')


def checks_block(cid):
    checks = data.doc_checks(cid)
    if checks is not None:
        st.markdown(checks_html(checks), unsafe_allow_html=True)


# ---------- cached files, callbacks ----------

@st.cache_data(show_spinner=False)
def docx(case_id, n, stamp):
    return data.docx_bytes(case_id, n)


def lookup(code):
    """-> (case id or None, normalized code or None). None code = what was typed is not a client code."""
    try:
        norm = data.normalize(code)
    except ValueError:
        return None, None
    case = data.by_code(norm)
    return (case["id"] if case else None), norm


def open_client(cid):
    st.session_state.update({"view": VIEWS[1], "open": cid, "find": ""})


def close_client():
    st.session_state["open"] = None


def go_page(step):
    st.session_state["pg"] = max(0, st.session_state.get("pg", 0) + step)


def live_search():
    """A text box sends its text only on Enter or when it loses focus. This one-line script presses Enter for the person a
    moment after they stop typing, so the list narrows while they type. It is attached again each time the list is drawn
    (the old copy dies with its frame), and its timer belongs to the page, not to the frame."""
    with st.container(key="livesearch"):
        st.iframe('<script>try{const p=parent,d=p.document;let t;if(p.__ceLive)d.removeEventListener("input",p.__ceLive,true);'
                  'p.__ceLive=ev=>{const i=ev.target;if(!i.matches||!i.matches(\'input[aria-label="Search by client code"]\'))return;'
                  'p.clearTimeout(t);t=p.setTimeout(()=>{["keydown","keypress","keyup"].forEach(k=>i.dispatchEvent(new p.KeyboardEvent(k,'
                  '{key:"Enter",code:"Enter",keyCode:13,which:13,charCode:13,bubbles:true})))},400)};'
                  'd.addEventListener("input",p.__ceLive,true)}catch(e){}</script>', height=1)


def pointer_mode():
    """A radio that was just clicked with the mouse counts as 'keyboard focused' for the browser, so its focus ring showed after
    every click. This one-line script marks the page while the mouse is in use (class ptr on <html>) and clears it on a key press;
    the css hides the ring only in that mode, so keyboard users keep it. Attached once per page, not once per run."""
    with st.container(key="pointer"):
        st.iframe('<script>try{const p=parent,d=p.document;if(!p.__cePtr){p.__cePtr=1;const h=d.documentElement;'
                  'd.addEventListener("pointerdown",()=>h.classList.add("ptr"),true);'
                  'd.addEventListener("keydown",()=>h.classList.remove("ptr"),true)}}catch(e){}</script>', height=1)


def make_drafts_for(code):
    st.session_state.update({"view": VIEWS[0], f"code_{st.session_state.get('form_n', 0)}": code})


def scroll_top():
    """After Generate, bring the run panel (drawn right under the heading) into view. A tiny iframe runs one line in the page."""
    with st.container(key="scroll"):
        st.iframe('<script>try{parent.document.querySelector("[data-testid=stMain]").scrollTo({top:0,behavior:"smooth"})}'
                  'catch(e){}</script>', height=1)


def pin_inputs(n):
    """Runs when Generate is pressed, before the page code. A text box sends its value when it loses focus, so it can arrive
    in the same message as this click. Streamlit drops such a value once the box is disabled for the run, so pin it first."""
    for key in (f"code_{n}", f"details_{n}"):
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]


def another():
    st.session_state.update({"job_cid": None, "form_n": st.session_state.get("form_n", 0) + 1})


def mark_downloaded(cid, kind, ce=0):
    if kind.endswith("clean"):
        try:
            data.finalise(cid, ce)
        except ValueError:
            return
    data.log(cid, "download", kind, ce)


# ---------- the run panel (running, stopping, done, stopped, failed) ----------

def run_html(j):
    stopping = j.state == "cancelling"
    cur = 0 if j.frac < READ else 1 if j.frac < 0.6 else 2
    cells = "".join(
        f'<div class="{"d" if i < cur else "n" if i == cur else ""}">'
        f'{icon("circle-check", 18) if i < cur else icon("loader-circle", 18, "spin") if i == cur else icon(ic, 18)}<span>{name}</span></div>'
        for i, (name, ic) in enumerate(PHASES))
    head = chip("stop", "Stopping", "loader-circle", True) if stopping else chip("now", "Writing", "loader-circle", True)
    msg = ("Stopping after the current step. Drafts already written stay." if stopping else
           "This can take a few minutes. You can open Client reports meanwhile; the drafts keep being written.")
    return (f'<div class="run solo"><div class="rh">{head}<span>Drafts for {e(j.code)}</span>'
            f'<span class="time">{clock(j.seconds())}</span></div>'
            f'<div class="bar live" role="progressbar" aria-label="Progress" aria-valuemin="0" aria-valuemax="100" '
            f'aria-valuenow="{int(j.frac * 100)}"><i style="width:{max(4, int(j.frac * 100))}%"></i></div>'
            f'<div class="phases">{cells}</div><p class="nowline">{e(j.label)}</p><p class="hint">{msg}</p></div>')


@st.fragment(run_every=1)
def run_panel(cid, new=False):
    """Redraws once a second while the worker runs; when it ends, the whole page redraws.
    new=True (New report page) adds "Create new report": the run goes on in the background and the form is blank again."""
    j = data.job(cid)
    if j is None or not j.active:
        st.rerun()
        return
    st.markdown(run_html(j), unsafe_allow_html=True)
    btns = st.columns([1, 1.7, 3.3], gap="small") if new else [st.container()]
    btns[0].button("Cancel", key="cancel", on_click=data.cancel_job, args=(cid,), disabled=j.state == "cancelling")
    if new and btns[1].button("Create new report", key="new_report", on_click=another):
        st.rerun()  # a click inside a fragment redraws only the fragment; the page must redraw to show the blank form
    if j.frac >= READ:  # the documents have been read, so the check is of this run
        checks_block(cid)


def result_html(j):
    ces = {c["no"]: c for c in data.load(j.cid)}
    rows, wrote, total = [], 0, 0
    asked = [n for n in data.CES if not j.result.get(n, {}).get("off")]  # Details may limit the run ("generate only CE 1")
    for n in data.CES:
        r = j.result.get(n, {})
        if r.get("off"):
            rows.append(f'<div>{cechip(n)}<span>Not asked for in Details.</span>{chip("wait", "Skipped")}</div>')
        elif r.get("ok") and n in ces:
            wrote += 1
            c = ces[n]
            flagged = sum(s["review"] for s in c["sections"])
            total += flagged
            more = f'{flagged} section{"s" if flagged != 1 else ""} to review' if flagged else "Nothing flagged"
            if mine := len(r.get("kept_edited") or []):  # sections taken from the client's own drafted report
                more = f'{mine} of your sections kept as written. {more}'
            rows.append(f'<div>{cechip(n)}<span>{e(c["title"])}</span><span class="by">{chip("ok", "Written", "check")}{e(more)}</span></div>')
        else:
            why = r.get("skipped") or r.get("error") or "Not written."
            rows.append(f'<div>{cechip(n)}<span>{e(why)}</span>{chip("stop", "Not written", "triangle-alert")}</div>')
    cw = data.coursework_only(j.cid, [n for n in data.CES if j.result.get(n, {}).get("ok")])
    warn = (f'<div class="callout h-lime">{icon("triangle-alert", 18)}<span>CE {", CE ".join(map(str, cw))} {"is" if len(cw) == 1 else "are"} '
            'only has a subject from the transcript, so it is mostly blank and marked for review. Describe the project in Details '
            'and generate again, or fill the blanks under Missing information.</span></div>') if cw else ""
    full = wrote == len(asked)
    head = (chip("ok", "Done", "circle-check"), f"Drafts ready for {j.code}") if full else \
        (chip("stop", "Partly done", "triangle-alert"), f"{wrote} of {len(asked)} drafts written")
    lead = ((f'<p class="nowline">{total} section{"s" if total != 1 else ""} to review across the drafts.</p>' if total else
             '<p class="nowline">Nothing is flagged in any of the drafts.</p>') if full else "")
    return (f'<div class="run solo {"done" if full else "stop"}"><div class="rh">{head[0]}<span>{e(head[1])}</span>'
            f'<span class="time">Took {clock(j.seconds())}</span></div>{lead}<div class="results">{"".join(rows)}</div>{warn}</div>')


def stopped_html(j):
    ces = {c["no"]: c for c in data.load(j.cid)}
    kept = len(ces)
    rows = "".join(
        f'<div>{cechip(n)}<span>{e(ces[n]["title"])}</span>{chip("ok", "Saved", "check")}</div>' if n in ces else
        f'<div>{cechip(n)}<span>Not written.</span>{chip("stop", "Not written", "triangle-alert")}</div>' for n in data.CES)
    return (f'<div class="run stop"><div class="rh">{chip("stop", "Stopped", "circle-stop")}<span>Drafts for {e(j.code)}</span>'
            f'<span class="time">Took {clock(j.seconds())}</span></div>'
            f'<div class="bar stopped"><i style="width:{max(4, int(j.frac * 100))}%"></i></div>'
            f'<p class="nowline">Drafts already written are kept. This client has {kept} of 3 drafts saved.</p>'
            f'<div class="results">{rows}</div>'
            f'<p class="note">{icon("rotate-cw", 16)}<span>Press Generate again at the bottom of this page to write all three. '
            'Earlier drafts are rewritten as each one is written, except sections changed since they were written.</span></p></div>')


def failed_html(j):
    return (f'<div class="run fail" role="alert"><div class="rh">{chip("review", "Failed", "circle-alert")}<span>No drafts were written</span></div>'
            f'<div class="cause">{icon("circle-alert", 20)}<p>{e(j.error)}</p></div>'
            f'<p class="note">{icon("circle-check", 16)}<span>Your documents and details are still here.</span></p>'
            f'<p class="note">{icon("rotate-cw", 16)}<span>Fix what the message says in the steps below, then press Try again '
            'at the bottom of this page.</span></p></div>')


# ---------- New report ----------

def home():
    n = st.session_state.setdefault("form_n", 0)
    j = data.job(st.session_state.get("job_cid") or "")
    running, finished = bool(j and j.active), bool(j and j.state == "done")
    lock = running or finished
    if running:  # the run is the only thing on the page (the steps are hidden by CSS while it runs and when it is done)
        heading(f"Writing drafts for {j.code}", "Start a new report or open Client reports meanwhile. The drafts keep being written.")
    elif finished:
        heading(f"Drafts for {j.code}", "Open them to read and download, or start another report.")
    else:
        heading("Make a new CE report", "Three short steps and one button. Each circle turns green when its part is done.")
    if st.session_state.pop("scroll_top", False):
        scroll_top()
    top = st.container(key="status")  # the run, its result and any stop or failure message are drawn here, under the heading

    with st.container(key="sec-a"):
        sa = st.empty()
        code = st.text_input("Client code", placeholder="PS-0011", key=f"code_{n}", disabled=lock)
        cid, norm = lookup(code)
        if code.strip() and not norm:
            st.markdown(f'<p class="fielderr" role="alert">{icon("circle-alert", 16)}<span>{e(CODE_HELP)}</span></p>',
                        unsafe_allow_html=True)
        elif norm:
            st.markdown('<p class="meta">' + ("Existing client. Details you type are added to the saved ones; earlier drafts are rewritten except sections changed since." if cid else
                        "New client. It is created when you generate.") + "</p>", unsafe_allow_html=True)

    with st.container(key="sec-b"):
        sb = st.empty()
        saved = data.files(cid) if cid else {s: [] for s in UPLOADS}
        ups, added = {}, {}
        for i, (slot, (label, req)) in enumerate(UPLOADS.items()):
            if i % 2 == 0:  # one row of two boxes at a time, so a long file list in one box never pushes the next row out of line
                cols = st.columns(2, gap="medium")
            with cols[i % 2]:
                lab = st.empty()
                ups[slot] = st.file_uploader(label, accept_multiple_files=True, key=f"up_{slot}_{n}", disabled=lock,
                                             label_visibility="collapsed", type=["docx"] if slot == "draft" else data.UPLOAD_TYPES)
                added[slot] = [f for f in ups[slot] if f.name not in saved[slot]]
                count = len(saved[slot]) + len(added[slot])
                state = chip("ok", f"{count} file{'s' if count != 1 else ''}", "check") if count else \
                    chip("blank", "Needed", "pencil-line") if req else chip("wait", "Optional")
                lab.markdown(f'<p class="slotlabel">{e(label)} {state}</p>', unsafe_allow_html=True)
                if saved[slot]:
                    st.markdown(f'<p class="saved">Saved: {e(", ".join(saved[slot]))}</p>', unsafe_allow_html=True)
        st.markdown('<p class="meta">My drafted CE reports: one Word file per CE (CE 1, 2, 3), with the usual headings. '
                    'Your text is kept exactly as written; the app only adds what is still empty, using your other documents and Details. '
                    'Older .doc, .ppt and .xls files: save them as .docx, .pptx or .xlsx first. '
                    'Slides that hold only pictures cannot be read as text: save the deck as a PDF.</p>', unsafe_allow_html=True)
        have = lambda slot: bool(saved[slot] or ups[slot])  # noqa: E731

    with st.container(key="sec-c"):
        sc = st.empty()
        details = st.text_area("Details about the client's real work", height=140, key=f"details_{n}", disabled=lock,
                               label_visibility="collapsed",
                               placeholder="Projects, the client's role, tools used, results, standards followed. "
                                           "You can also give an instruction, for example: generate only CE 1.")

    a_ok, b_ok = bool(norm), have("transcript") and have("resume")
    ready = a_ok and b_ok
    nfiles = sum(len(saved[s]) + len(added[s]) for s in UPLOADS)
    bad = bool(code.strip() and not norm)
    sa.markdown(sec_head("user-round", "brand", "Client", "Use the code, never the name", "fail" if bad else "done" if a_ok else "now",
                         "Check the code" if bad else norm if a_ok else None), unsafe_allow_html=True)
    sb.markdown(sec_head("files", "sky", "Documents", "PDF, Word, PowerPoint, Excel, CSV, JPG, PNG or TXT", "done" if b_ok else "now" if a_ok else "wait",
                         f"{nfiles} files" if b_ok else None), unsafe_allow_html=True)
    sc.markdown(sec_head("pencil-line", "violet", "Details", "Anything the documents do not say",
                         "done" if details.strip() else "opt"), unsafe_allow_html=True)

    with st.container(key="sec-last"):
        se = st.empty()
        if running:
            with top:
                run_panel(j.cid, new=True)
            st.markdown('<p class="meta">Progress is at the top of this page.</p>', unsafe_allow_html=True)
            es, el = "now", "Writing"
        elif finished:
            with top:
                st.markdown(result_html(j), unsafe_allow_html=True)
                checks_block(j.cid)
                cols = st.columns([1.2, 1.5, 2.3], gap="small")
                cols[0].button("Open the drafts", type="primary", key="open_drafts", on_click=open_client, args=(j.cid,))
                cols[1].button("Start another report", key="another", on_click=another)
            st.markdown('<p class="meta">The result is at the top of this page.</p>', unsafe_allow_html=True)
            full = all(r.get("ok") for r in j.result.values() if not r.get("off"))
            es, el = ("done", "Done") if full else ("stop", "Partly done")
        else:
            failed, stopped = (bool(j and j.cid == cid and j.state == s_) for s_ in ("failed", "cancelled"))
            if stopped:
                with top:
                    st.markdown(stopped_html(j), unsafe_allow_html=True)
                    if j.frac >= READ:
                        checks_block(j.cid)
            elif failed:
                top.markdown(failed_html(j), unsafe_allow_html=True)
            needs = [t for ok, t in ((a_ok, "a client code"), (have("transcript"), "a transcript"), (have("resume"), "a resume or CV")) if not ok]
            if needs:
                st.markdown('<p class="need"><span>Still needed:</span>' + "".join(chip("wait", t) for t in needs) + "</p>", unsafe_allow_html=True)
            else:
                st.markdown('<p class="meta">Ready. This writes three drafts' +
                            (". For this client it rewrites the earlier drafts but keeps every section changed since it was written; "
                             "saved details, facts and the own-work confirmation stay." if cid else " and creates this client.") + "</p>",
                            unsafe_allow_html=True)
            held = data.untracked(cid) if cid else 0
            replace = held and st.checkbox(
                f"Also replace {held} earlier section{'s' if held != 1 else ''} with no record of who wrote them. "
                "Without this they are kept.", key=f"replace_{n}")
            label = "Try again" if failed else "Generate again" if stopped else "Generate three drafts"
            # always enabled: a text box sends its value only when it loses focus, so "ready" can lag one click behind.
            # What is missing is checked here, on the click, with the values of this run.
            clicked = st.button(label, type="primary", key="retry" if failed or stopped else "gen", on_click=pin_inputs, args=(n,))
            es = "fail" if failed else "stop" if stopped else "now" if ready else "wait"
            el = "Failed" if failed else "Stopped" if stopped else "Ready" if ready else None
            if clicked and not ready:
                say("Nothing was started. Add what is listed above, then press the button again.", "warn")
            elif clicked:
                try:
                    cid = cid or data.new_case(norm)
                    data.save_uploads(cid, ups)
                    data.start_job(cid, norm, details, norm, replace_untracked=bool(replace))
                    st.session_state.update({"job_cid": cid, "scroll_top": True})
                    st.rerun()
                except ValueError as ex:
                    say(str(ex), "err")
        se.markdown(sec_head("file-plus", "pink", "Generate", "Three drafts to review", es, el), unsafe_allow_html=True)


# ---------- Client reports ----------

def describe(r):
    if r["k"] == "download":
        no = r["text"][2:]
        return ("Downloaded all 3 (.docx)" if r["text"] == "all" else f"Downloaded CE {no[:-5]} clean (.docx)"
                if no.endswith("clean") else f"Downloaded CE {no} (.docx)")
    return {"cancelled": "Run stopped"}.get(r["k"], r["text"])


def activity_html(hist):
    rows = "".join(f'<div><span class="ai h-{ACT.get(r["k"], ("history", "gray"))[1]}">{icon(ACT.get(r["k"], ("history", "gray"))[0], 16)}</span>'
                   f'<span>{e(describe(r))}</span><span class="at">{e(when(r["t"]))}</span></div>' for r in reversed(hist[-8:]))
    return f'<div class="act">{rows}</div>'


def _download(label, getter, name, mime, cid, kind, key, ce_no=0):
    """One download button with its states: plain, error (file could not be built), and 'Downloaded' after a click.
    Drawn into whatever container is open, so the CE header can put its note beside it."""
    try:
        blob = getter()
    except Exception:  # plain words; details stay out of the page
        say("The file could not be prepared. Please try again.", "err")
        return
    st.download_button(label, blob, file_name=name, mime=mime, key=key, on_click=mark_downloaded, args=(cid, kind, ce_no))


def got_note(cid, kind, under=False):
    """'Downloaded 15:38' after a click. under = it sits under the top-right button, so it is right-aligned."""
    at = data.downloaded_at(cid, kind)
    if at:
        st.markdown(f'<div{" class=gotr" if under else ""}><span class="got">{icon("check", 16)}Downloaded {e(when(at))}</span></div>',
                    unsafe_allow_html=True)


def bulk_download(cid, code, ces):
    """One click, every Word file as its own download (no zip). The helper is bulk.py; a hidden button logs the click."""
    try:
        from bulk import download_all
    except ImportError:
        return
    files = [(f"{code}_CE{c['no']}.docx", docx(cid, c["no"], c["stamp"]), DOCX) for c in ces]
    st.button("Log download", key=f"logall_{cid}", on_click=mark_downloaded, args=(cid, "all"))
    download_all(files, f"Download all {len(files)} (.docx)", key=f"bulk_{cid}", log_key=f"logall_{cid}")
    got_note(cid, "all", under=True)


def tick(cid, n, key, wkey):
    """A section box was clicked: save the tick or take it back. The box is drawn again from what is saved, so a tick that
    could not be saved (no name) shows as not ticked."""
    try:
        data.set_review(cid, n, key, st.session_state.get(f"rvby_{cid}_{n}", ""), st.session_state[wkey])
    except ValueError:
        pass


def missing_panel(cid, ce, busy):
    n = ce["no"]
    gaps, undo = data.missing_info(cid, n)
    if not gaps and not undo:
        return
    prefix = f"missing_{cid}_{n}"
    with st.expander(f"Missing information · {len(gaps)} question(s)"):
        if busy:
            st.caption("Wait for the draft run to finish before updating missing information.")
            return
        pending = st.session_state.get(prefix)
        if pending:
            proposal, edits = pending
            for item in proposal["items"]:
                st.text(item["question"] + " → " + proposal["replacements"].get(item["id"], "Omit optional placeholder"))
            st.caption("Review the exact section text before accepting.")
            labels = {s["key"]: s["label"] for s in ce["sections"]}
            for key, (before, after) in edits.items():
                st.caption(labels.get(key, key))
                st.code(before, language=None)
                st.code(after, language=None)
            left, right = st.columns(2)
            if left.button("Accept changes", key=prefix + "_accept", type="primary"):
                try:
                    data.accept_missing(cid, n, proposal)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    st.session_state.pop(prefix, None)
                    st.rerun()
            if right.button("Reject changes", key=prefix + "_reject"):
                st.session_state.pop(prefix, None)
                st.rerun()
            return
        if gaps:
            by_id = {g["id"]: g for g in gaps}
            chosen = st.multiselect("Select missing items", list(by_id), format_func=lambda i:
                                    f"{by_id[i]['question']} · {by_id[i]['targets'][0]['label']}",
                                    max_selections=12, key=prefix + "_items")
            answers, omit = {}, []
            for gid in chosen:
                g = by_id[gid]
                labels = ', '.join(dict.fromkeys(t["label"] for t in g["targets"]))
                st.caption(f"{labels} · {len(g['targets'])} occurrence(s) · {g['status']}")
                if g["evidence"]:
                    st.text(g["evidence"])
                if g["ocr"]:
                    st.caption("OCR excerpt. Confirm it against the source before using it.")
                    st.text(g["ocr"])
                if g["optional"] and st.checkbox("Omit optional placeholder", key=prefix + gid + "_omit"):
                    omit.append(gid)
                    answers[gid] = ""
                else:
                    if g["suggestion"]:
                        st.caption("Suggested from your project files. Read it, edit it if needed, then click Update Missing Content.")
                    answers[gid] = st.text_area(g["question"], value=g["answer"] or g["suggestion"], max_chars=2000,
                                                key=prefix + gid)
            polish = st.checkbox("Request AI wording for complex answers", key=prefix + "_polish") if chosen else False
            if st.button("Update Missing Content", key=prefix + "_preview", disabled=not chosen):
                try:
                    st.session_state[prefix] = data.preview_missing(cid, n, answers, polish=polish, omit=omit)
                except ValueError as exc:
                    st.error(str(exc))
                except Exception:
                    st.error("Could not prepare the changes. Please try again.")
                else:
                    st.rerun()
        if undo and st.button("Undo last missing update", key=prefix + "_undo"):
            try:
                data.undo_missing(cid, n)
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.rerun()


def review_panel(cid, code, ce):
    """After the applicant has read the draft: tick each section they read and restated, then download the clean Word file."""
    n, state = ce["no"], data.review_state(cid, ce["no"])
    st.session_state.setdefault(f"rvby_{cid}_{n}", state["by"])
    with st.container(key=f"review-{n}"):
        st.markdown(f'<div class="callout h-brand">{icon("shield-check", 18)}<span><b>Applicant review.</b> Tick each section after '
                    'you have read it and restated it in your own words. Final export also checks missing information, figures '
                    'and factual findings.</span></div>', unsafe_allow_html=True)
        by = st.text_input("Your name (the applicant)", key=f"rvby_{cid}_{n}", placeholder="Type your name, then press Enter").strip()
        cols = st.columns(3)
        for i, s in enumerate(ce["sections"]):
            wkey, saved = f"rv_{cid}_{n}_{s['key']}", s["key"] in state["ticked"]
            st.session_state[wkey] = saved  # what is saved is the truth (a new draft run clears the ticks)
            cols[min(i // 4, 2)].checkbox(s["label"], key=wkey, on_change=tick, args=(cid, n, s["key"], wkey),
                                          disabled=not s["paras"] or not (by or saved))
        if state["blockers"]:
            st.markdown(f'<p class="meta">{len(state["ticked"])} of {len(ce["sections"])} sections ticked. '
                        f'{e(" ".join(state["blockers"]))}</p>', unsafe_allow_html=True)
            if not state["working"]:
                _download(f"Download reviewed working copy CE {n} (.docx)", lambda: data.reviewed_docx_bytes(cid, n),
                          f"{code}_CE{n}_reviewed.docx", DOCX, cid, f"ce{n}reviewed", f"dlw_{cid}_{n}", n)
        else:
            with st.container(horizontal=True, vertical_alignment="center", key=f"cbar-{n}"):
                _download(f"Download clean CE {n} (.docx)", lambda: data.clean_docx_bytes(cid, n),
                          f"{code}_CE{n}_clean.docx", DOCX, cid, f"ce{n}clean", f"dlc_{cid}_{n}", n)
                got_note(cid, f"ce{n}clean")


COLS = [2.2, 1, 1.2, 1.2, 1.3, 1.7, .35]  # Client, Drafts, To review, Figure slots, Created, State, the arrow


@st.fragment(run_every=2)
def live_state(cid):
    """The State cell of a client whose run is going: it counts up in place; when the run ends the page redraws with the result."""
    jr = data.job(cid)
    if jr is None or not jr.active:
        st.rerun()
        return
    st.markdown(chip("stop", "Stopping", "loader-circle", True) if jr.state == "cancelling" else
                chip("now", f"Writing {int(jr.frac * 100)}%", "loader-circle", True), unsafe_allow_html=True)


def client_row(r):
    jr = data.job(r["id"])
    running = bool(jr and jr.active)
    state = (chip("wait", "No drafts") if not r["drafts"] else chip("wait", "Review required", "triangle-alert") if r["review"]
             else chip("ok", "Drafted", "check"))
    with st.container(key=f"row-c{hue_no(r['code'])}-{r['id']}"):
        cs = st.columns(COLS, vertical_alignment="center")
        cs[0].button(r["code"], key=f"open_{r['id']}", type="tertiary", on_click=open_client, args=(r["id"],))  # a click anywhere on the row presses this
        d = r["drafts"]
        cells = (f"{d} of 3" if d else "None yet", str(r["review"]) if d else "n/a", str(r["figures"]) if d else "n/a", day(r["created"]))
        for i, (c, text) in enumerate(zip(cs[1:5], cells)):
            tag = level_tag(r["top"]) if i == 1 and r["review"] else ""  # the count, then how serious the worst flag is
            c.markdown(f'<span class="cell{" dim" if text in ("n/a", "None yet") else ""}">{e(text)}</span>{tag}', unsafe_allow_html=True)
        with cs[5]:
            if running:
                live_state(r["id"])
            else:
                st.markdown(state, unsafe_allow_html=True)
        cs[6].markdown(f'<span class="go">{icon("chevron-right", 18)}</span>', unsafe_allow_html=True)


def stats_html(ces):
    flagged = sum(s["review"] for c in ces for s in c["sections"])
    figures = sum(len(s["figures"]) for c in ces for s in c["sections"])
    blanks = sum(len(re.findall(r"\[MISSING", p, re.I)) for c in ces for s in c["sections"] for _, p in s["paras"])
    tiles = (("file-check", "green", len(ces), "of 3 drafts written"), ("triangle-alert", "rose", flagged, "sections to review"),
             ("pencil-line", "lime", blanks, "blanks to fill"), ("image", "sky", figures, "figure slots open"))
    return '<div class="stats">' + "".join(
        f'<div class="stat h-{h}"><span class="si">{icon(ic, 20)}</span><b>{num}</b><small>{label}</small></div>'
        for ic, h, num, label in tiles) + "</div>"


def client_page(row, ces):
    cur, code = row["id"], row["code"]
    st.button("All clients", key="back", type="tertiary", on_click=close_client)
    top = st.columns([3, 2], vertical_alignment="top", gap="medium")
    top[0].markdown(f'<div class="who">{avatar(code, True)}<div><h2>{e(code)}</h2><p>Created {e(day(row["created"]))}</p></div></div>',
                    unsafe_allow_html=True)
    jc = data.job(cur)
    if jc and jc.active:
        st.markdown('<div style="height:20px"></div>', unsafe_allow_html=True)
        run_panel(cur)
    else:
        checks_block(cur)
    if not ces:
        st.markdown('<div style="height:20px"></div>', unsafe_allow_html=True)
        empty("file-text", "brand", f"No drafts yet for {code}", "Add the documents and details, then generate.")
        st.button(f"Make drafts for {code}", type="primary", key="make", on_click=make_drafts_for, args=(code,))
        return
    with top[1]:
        bulk_download(cur, code, ces)
    st.markdown('<div style="height:18px"></div>' + stats_html(ces), unsafe_allow_html=True)
    hist, (files, found) = data.history(cur), all_sources(ces)
    tabs = st.tabs([f"CE {c['no']}" for c in ces] + ([f"Sources ({len(files) + len(found)})"] if files or found else []) + [f"Activity ({len(hist)})"])
    for tab, ce in zip(tabs, ces):
        with tab:
            with st.container(horizontal=True, vertical_alignment="center", key=f"bar-{ce['no']}"):  # the CE header: the download, then its note
                st.caption("Review draft")
                _download(f"Download CE {ce['no']} (.docx)", lambda ce=ce: docx(cur, ce["no"], ce["stamp"]),
                          f"{code}_CE{ce['no']}.docx", DOCX, cur, f"ce{ce['no']}", f"dl_{cur}_{ce['no']}", ce["no"])
                got_note(cur, f"ce{ce['no']}")
            preview(ce)
            missing_panel(cur, ce, bool(jc and jc.active))
            review_panel(cur, code, ce)
    if files or found:
        with tabs[len(ces)]:
            sources_tab(cur, files, found, data.section_labels(), {c["no"]: data.reading(cur, c["no"]) for c in ces})
    with tabs[-1]:
        st.markdown(activity_html(hist) if hist else '<p class="meta">Nothing yet.</p>', unsafe_allow_html=True)


def clients():
    rows_all = data.overview()
    cur = st.session_state.get("open")
    mine = next((r for r in rows_all if r["id"] == cur), None)
    if cur and not mine:
        st.session_state["open"] = cur = None
    if mine:
        client_page(mine, data.load(cur, pictures=True))
        return
    heading("Client reports", "Pick a client to read the three drafts and download them.")
    q = st.text_input("Search by client code", placeholder="Search by client code, for example 0011", key="find", label_visibility="collapsed",
                      on_change=lambda: st.session_state.update(pg=0))
    live_search()
    squash = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())  # noqa: E731
    shown = [r for r in rows_all if squash(q) in squash(r["code"])]
    if not rows_all:
        empty("users", "brand", "No clients yet", "A client appears here after you make the first report.")
        st.button("Make the first report", type="primary", key="first", on_click=lambda: st.session_state.update(view=VIEWS[0]))
    elif not shown:
        st.markdown(f'<div class="empty nomatch h-gray" role="status"><span class="ei">{icon("search", 22)}</span>'
                    f'<b>No client matches "{e(q.strip())}"</b><p>Check the code, or search with only the digits, for example 0011.</p></div>',
                    unsafe_allow_html=True)
        st.button("Clear search", key="clear", on_click=lambda: st.session_state.update(find="", pg=0))
    else:
        pages = max(1, -(-len(shown) // PAGE))
        pg = st.session_state["pg"] = min(st.session_state.get("pg", 0), pages - 1)
        part = shown[pg * PAGE:(pg + 1) * PAGE]
        with st.container(key="table"):  # header, rows and footer touch (no gap), so the lines run unbroken
            with st.container(key="listhead"):
                head = st.columns(COLS, vertical_alignment="center")
                for c, t in zip(head, ["Client", "Drafts", "To review", "Figure slots", "Created", "State", ""]):
                    c.markdown(f'<p class="lh">{t}</p>', unsafe_allow_html=True)
            with st.container(key="rows"):
                for r in part:
                    client_row(r)
            with st.container(key="pager"):
                cs = st.columns([6, 1, 1] if pages > 1 else [1], vertical_alignment="center")
                found = f' matching "{e(q.strip())}"' if q.strip() else ""
                cs[0].markdown(f'<p class="meta">Showing {pg * PAGE + 1} to {pg * PAGE + len(part)} of {len(shown)} client'
                               f'{"s" if len(shown) != 1 else ""}{found}</p>', unsafe_allow_html=True)
                if pages > 1:
                    cs[1].button("Previous", key="prev", disabled=pg == 0, on_click=go_page, args=(-1,))
                    cs[2].button("Next", key="next", disabled=pg >= pages - 1, on_click=go_page, args=(1,))


# ---------- page ----------

with st.sidebar:
    st.markdown(f'<div class="brand">{MARK}CE Coach</div>', unsafe_allow_html=True)
    view = st.radio("View", VIEWS, key="view", label_visibility="collapsed")
    recent = data.recent()  # only codes are needed here, so not the full overview (that reads every draft of every client)
    if recent:
        st.markdown('<p class="navlabel">Recent clients</p>', unsafe_allow_html=True)
    for r in recent:
        with st.container(key=f"side-c{hue_no(r['code'])}-{r['id']}"):
            st.button(r["code"], key=f"side_{r['id']}", type="tertiary", on_click=open_client, args=(r["id"],))
    login.sidebar(who)
pointer_mode()
if view == VIEWS[0]:
    home()
else:
    clients()  # a plain if: a bare "a() if x else b()" line would print the returned None on the page
