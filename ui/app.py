"""CE Coach, Phase 1. Home tab: make a new CE report (client code, documents, details). Client reports tab: search
clients by code, open one, read the 3 drafts, download them. Start it with run.bat in the project folder."""
import html
import re
import time

import streamlit as st

import data
from style import CSS

st.set_page_config(page_title="CE Coach", layout="centered")
st.markdown(CSS, unsafe_allow_html=True)
data.start()
e = html.escape

UPLOADS = {"transcript": "Transcripts (required)", "resume": "Resume or CV (required)",
           "letter": "Reference and experience letters", "project": "Own project files and earlier drafts"}
CODE_HELP = "Use a client code like PS-0011 or AD-556: letters, a dash, then numbers. Do not type the client's name."
TOKEN = re.compile(r"(\[MISSING[^\]]*\]|\[FIGURE\s*\d+\s*:[^\]]*\])", re.I)
FIG = re.compile(r"\[FIGURE\s*(\d+)\s*:\s*([^\]]*)\]", re.I)
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def step(n, title, hint=""):
    num = f'<span class="n">{n:02d}</span>' if n else ""
    st.markdown(f'<div class="step">{num}<h2>{e(title)}</h2><p>{e(hint)}</p></div><hr class="rule">',
                unsafe_allow_html=True)


def note(text, err=True):
    st.markdown(f'<div class="note{" err" if err else ""}">{e(text)}</div>', unsafe_allow_html=True)


def scroll_top():
    """After Generate, bring the progress card (it sits under the heading) into view. One line runs in the page."""
    st.iframe('<script>try{parent.document.querySelector("[data-testid=stMain]").scrollTo({top:0,behavior:"smooth"})}'
              'catch(e){}</script>', height=1)


def heading(title, lede):
    st.markdown(f'<h1 class="title">{e(title)}</h1><p class="lede">{e(lede)}</p>', unsafe_allow_html=True)


def inline(text):
    """Escape a paragraph, then mark blanks and figure slots."""
    out = []
    for part in TOKEN.split(text):
        m = FIG.fullmatch(part)
        if m:
            out.append(f'<span class="slot"><b>Figure {m.group(1)}</b>{e(m.group(2).strip() or "Add what the image shows")}</span>')
        elif part[:8].upper() == "[MISSING":
            out.append(f'<mark class="miss">{e(part)}</mark>')
        else:
            out.append(e(part))
    return "".join(out)


def section_html(s):
    flag = ""
    if s["review"]:
        why = "".join(f"<li>{e(r)}</li>" for r in s["reasons"])
        flag = f'<span class="flag">Review required</span><ul class="why">{why}</ul>'
    body = "".join(f'<p><span class="pn">{no}</span>{inline(p)}</p>' for no, p in s["paras"]) or \
        '<p class="empty">Not drafted yet</p>'
    return f'<div class="sec"><div class="margin">{flag}</div><div><h4>{e(s["label"])}</h4>{body}</div></div>'


def preview(ce):
    general = "".join(f"<li>{e(g)}</li>" for g in ce["general"])
    general = f'<ul class="why general">{general}</ul>' if general else ""
    if ce["missing"]:
        general = (f'<div class="note">Facts still missing: {e(", ".join(ce["missing"]))}. '
                   'Add them in Details on the Home tab and generate again.</div>') + general
    st.markdown(f'<div class="paper"><h3>{e(ce["title"])}</h3><p class="sub">Career Episode {ce["no"]}</p>'
                f'<div class="note">{e(ce["note"])}</div>{general}'
                + "".join(section_html(s) for s in ce["sections"]) + "</div>", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def docx(case_id, n, stamp):
    return data.docx_bytes(case_id, n)


@st.cache_data(show_spinner=False)
def bundle(case_id, stamp):
    return data.zip_bytes(case_id)


def lookup(code):
    """-> (case id or None, normalized code or None). None code = what was typed is not a client code."""
    try:
        norm = data.normalize(code)
    except ValueError:
        return None, None
    case = data.by_code(norm)
    return (case["id"] if case else None), norm


# ---------- Home: make a new CE report ----------

def ce_list(nos):
    names = [f"CE {n}" for n in nos] or ["Drafts"]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def progress_html(label, frac, step, secs, code):
    """Card shown while the drafts are written: the stages, where it is now, the time so far."""
    items = []
    for i, name in enumerate(data.STEPS):
        state = "done" if i < step else "now" if i == step else "todo"
        more = f"<em>{e(label)}</em>" if state == "now" and "Episode" in label else ""
        items.append(f'<li class="{state}"><span class="dot"></span><span>{e(name)}{more}</span></li>')
    return (f'<div class="run"><div class="runhead"><b>Writing the drafts for {e(code)}</b>'
            f'<span class="clock">{int(secs) // 60}:{int(secs) % 60:02d}</span></div>'
            f'<div class="bar"><i style="width:{int(frac * 100)}%"></i></div><ol class="steps">{"".join(items)}</ol>'
            '<p class="meta">Keep this tab open. It usually takes 1 to 3 minutes.</p></div>')


def result_html(code, written, skipped, thin=()):
    """Which drafts were written, which were not and why. One line per reason, never repeated."""
    head = (f"All 3 drafts are ready for {e(code)}" if len(written) == 3 else
            f"{len(written)} of 3 drafts written for {e(code)}" if written else f"No drafts written for {e(code)}")
    rows = []
    if written:
        rows.append(f'<li><b>{e(ce_list(written))}</b><span><i class="tag">Written</i>Open in the Client reports '
                    'tab.</span></li>')
    if thin:
        rows.append(f'<li><b>{e(ce_list(thin))}</b><span><i class="flag">Needs facts</i>Only a subject on the '
                    'transcript names this project. The client must give the real steps, numbers and results.</span></li>')
    rows += [f'<li><b>{e(ce_list(nos))}</b><span><i class="flag">Not written</i>{e(why)}</span></li>'
             for nos, why in skipped]
    more = ('<p class="meta">Your files are saved. Add the missing details below and press Generate again.</p>'
            if skipped or thin else "")
    return f'<div class="result"><b class="head">{head}</b><ul class="rows">{"".join(rows)}</ul>{more}</div>'


def home():
    heading("Make a new CE report", "Enter the client code, upload the documents, add the details, and get three "
                                    "drafts to review.")
    box = st.empty()  # under the heading: the last result, then the live progress card while the drafts are written
    if st.session_state.get("home_result"):  # stays until the next run, so the reasons are there while you fix them
        box.markdown(result_html(*st.session_state["home_result"]), unsafe_allow_html=True)
    n = st.session_state.setdefault("form_n", 0)  # bumped after a full success so the form starts empty again

    step(1, "Client", "Use the code, never the name")
    code = st.text_input("Client code", placeholder="PS-0011", key=f"code_{n}")
    cid, norm = lookup(code)
    if code.strip() and not norm:
        note(CODE_HELP)
    elif norm:
        st.markdown('<p class="meta">' + ("Existing client. New drafts replace the earlier ones." if cid else
                    "New client. It is created when you generate.") + "</p>", unsafe_allow_html=True)

    step(2, "Documents", "PDF, Word, PowerPoint, Excel, CSV, JPG, PNG or TXT")
    saved = data.files(cid) if cid else {s: [] for s in UPLOADS}
    ups, cols = {}, st.columns(2)
    for i, (slot, label) in enumerate(UPLOADS.items()):
        with cols[i % 2]:
            ups[slot] = st.file_uploader(label, accept_multiple_files=True, key=f"up_{slot}_{n}",
                                         type=data.UPLOAD_TYPES)
            if saved[slot]:
                st.markdown(f'<p class="saved">Saved: {e(", ".join(saved[slot]))}</p>', unsafe_allow_html=True)
    have = lambda slot: bool(saved[slot] or ups[slot])  # noqa: E731

    step(3, "Details", "Anything the documents do not say")
    details = st.text_area("Details about the client's real work", height=140, key=f"details_{n}",
                           label_visibility="collapsed",
                           placeholder="Projects, the client's role, tools used, results, standards followed.")
    own = st.checkbox("The projects are the client's own work. The client will read every draft and restate it "
                      "in their own words.", key=f"own_{n}")
    who = st.text_input("Confirmed by (initials or client code)", key=f"who_{n}")
    needs = [t for ok, t in ((bool(norm), "a client code"), (have("transcript"), "a transcript"),
                             (have("resume"), "a resume or CV"), (own, "the confirmation"),
                             (bool(who.strip()), "who confirmed it")) if not ok]
    if needs:
        st.markdown(f'<p class="meta">Still needed: {e(", ".join(needs))}.</p>', unsafe_allow_html=True)

    # never disabled: a text box sends its value only when it loses focus, so "ready" could lag one click behind.
    # What is missing is checked on the click, with the values of this run.
    if st.button("Generate three drafts", type="primary"):
        if needs:
            note("Nothing was started. Add what is listed above, then press the button again.")
            return
        st.session_state.pop("home_result", None)
        t0, stage = time.time(), [0]
        scroll_top()

        def progress(label, frac=0.0, *_):
            stage[0] = max(stage[0], data.step_of(label) or 0)  # never steps back
            box.markdown(progress_html(str(label), frac, stage[0], time.time() - t0, norm), unsafe_allow_html=True)

        progress("Starting")
        try:
            cid = cid or data.new_case(norm)
            data.save_uploads(cid, ups)
            written, skipped = data.outcome(data.generate(cid, details, who.strip(), on_progress=progress))
        except (data.NotReady, ValueError) as ex:
            written, skipped = [], [([], str(ex))]
        except Exception:  # plain words for the user, details stay out of the page
            written, skipped = [], [([], "The drafts could not be written. Please try again.")]
        st.session_state["home_result"] = (norm, written, skipped, data.coursework_only(cid, written) if cid else [])
        if written:  # the Client reports tab already points at this client
            st.session_state.update({"open": cid, "find": ""})
        if len(written) == 3:  # all done: the next client starts with an empty form
            st.session_state["form_n"] = n + 1
        st.rerun()


# ---------- Client reports: search, list, open ----------

def reports(cid, code):
    ces = data.load(cid)
    st.markdown(f'<div class="step"><h2>{e(code)}</h2><p>Reports</p></div><hr class="rule">', unsafe_allow_html=True)
    if not ces:
        note("No reports yet for this client. Make one on the Home tab.", err=False)
        return
    flagged = sum(s["review"] for c in ces for s in c["sections"])
    figures = sum(len(s["figures"]) for c in ces for s in c["sections"])
    st.markdown(f'<div class="summary"><div><b>{len(ces)}</b><span>Drafts</span></div>'
                f'<div><b>{flagged}</b><span>Sections to review</span></div>'
                f'<div><b>{figures}</b><span>Figure slots</span></div></div>', unsafe_allow_html=True)
    stamp = "".join(c["stamp"] for c in ces)
    st.download_button("Download all (.zip)", bundle(cid, stamp), file_name=f"{code}_career-episodes.zip",
                       mime="application/zip", key=f"dl_all_{cid}")
    for tab, ce in zip(st.tabs([f"CE {c['no']}" for c in ces]), ces):
        with tab:
            st.download_button(f"Download CE {ce['no']} (.docx)", docx(cid, ce["no"], ce["stamp"]),
                               file_name=f"{code}_CE{ce['no']}.docx", mime=DOCX, key=f"dl_{cid}_{ce['no']}")
            preview(ce)


def listing(rows):
    head = ("<div class='row head'><span>Client code</span><span>Reports</span><span>To review</span>"
            "<span>Figure slots</span><span>Created</span></div>")
    body = "".join(f"<div class='row'><b>{e(r['code'])}</b><span>{r['drafts'] or 'None yet'}</span>"
                   f"<span>{r['review'] if r['drafts'] else '-'}</span><span>{r['figures'] if r['drafts'] else '-'}</span>"
                   f"<span>{e(r['created'])}</span></div>" for r in rows)
    st.markdown(f'<div class="list">{head}{body}</div>', unsafe_allow_html=True)


def clients():
    heading("Client reports", "Search by client code, then open a client to read and download the drafts.")
    step(None, "Clients", "Newest first")
    rows = data.overview(st.text_input("Search by code", placeholder="Part of a code, for example 0011", key="find"))
    if not rows:
        note("No client matches.", err=False)
        return
    listing(rows)
    codes = {r["id"]: r["code"] for r in rows}
    if st.session_state.get("open") not in codes:
        st.session_state.pop("open", None)
    pick = st.selectbox("Open a client", ["", *codes], format_func=lambda i: codes.get(i, "Choose a client code"),
                        key="open")
    if pick:
        reports(pick, codes[pick])


st.markdown('<p class="brand">CE Coach</p>', unsafe_allow_html=True)
tab_home, tab_clients = st.tabs(["Home", "Client reports"])
with tab_home:
    home()
with tab_clients:
    clients()
