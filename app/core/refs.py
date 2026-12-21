"""Sources shown beside a CE in the app: the client's own files it was built from, and valid references.

App view only. Nothing here goes into the draft text or the Word file, and no model is called. References are found
only in OpenAlex or Crossref results, kept only when the paper is reliable and its title or abstract shares clear
distinctive words with the CE text (same idea as figures.pick), and shown only when its DOI link answers. A network
failure or no match gives no references and never touches the CE. Standards are the ones the client's Fact Sheet names.
"""
import re
from urllib.parse import quote_plus

import httpx

from . import db, facts, facts_fill, figures, llm, outline, projects, rules, sources

MAX_PAPERS = 3  # references kept per CE
MAX_CHECKS = 6  # DOI links tried per CE
SEARCH_LIMIT = 12
DOI_TIMEOUT = 5  # seconds
SEARCH = "https://www.google.com/search?q="  # a standard is shown as a web search, never as a guessed document link
_GENERIC = figures._STOP | {  # common in engineering titles and in every CE: no evidence on their own
    "design", "analysis", "study", "studies", "based", "approach", "method", "methods", "system", "systems",
    "performance", "development", "application", "applications", "review", "effect", "effects", "model", "models",
    "work", "works", "process", "result", "results", "paper", "research", "case", "data", "technique", "novel"}


def _words(text):
    """Distinctive words (4+ letters, no common ones), plural s removed."""
    return {w[:-1] if len(w) > 4 and w.endswith("s") else w
            for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in _GENERIC}


def reliable(p):
    """A result may be shown only with a title, authors, a year and a DOI; as a journal article, proceedings paper or
    book chapter (not a preprint, repository copy, report or web page); and not retracted. Pure."""
    return bool(p.get("title") and p.get("authors") and p.get("year") and p.get("doi")
                and p.get("kind") in sources.KINDS and not p.get("retracted"))


def _score(p, text):
    """Distinctive words shared by `text` and the paper's title and abstract, 0 unless the match is clear: at least 2
    words from the title and at least 3 in all."""
    w = _words(text)
    n_all = len(w & _words(f"{p['title']} {p.get('abstract') or ''}"))
    return n_all if len(w & _words(p["title"])) >= 2 and n_all >= 3 else 0


def fits(p, text):
    return _score(p, text) > 0


def choose(results, texts):
    """[(paper, section)] for the results that are reliable, not a duplicate (DOI or title) and fit one of `texts`
    {section: text}, the most cited first; the section is the one sharing most words (a tie goes to the first)."""
    seen, out = set(), []
    for p in sorted((r for r in results if reliable(r)), key=lambda r: -(r.get("cited_by") or 0)):
        keys = {p["doi"], sources._norm_title(p["title"])}
        score = {k: _score(p, t) for k, t in texts.items()}
        best = max(score, key=score.get, default=None)
        if not keys & seen and best and score[best]:
            out.append((p, best))
        seen |= keys
    return out


def doi_answers(doi):
    """True when doi.org knows the DOI (it answers with a redirect to the publisher, or a page). One short HEAD request;
    the publisher page itself is not fetched because many publishers refuse programs. Any error is False."""
    try:
        return httpx.head(f"https://doi.org/{doi}", headers=sources.HEADERS, timeout=DOI_TIMEOUT,
                          follow_redirects=False).status_code < 400
    except Exception:
        return False


def _cite(p):
    return ". ".join(x for x in (f"{p['authors']} ({p['year']})", p["title"].rstrip("."), p.get("journal")) if x) + "."


def _find(case_id, ce_no, project):
    fl = facts.get_facts(case_id, ce_no)["fields"]
    bg = rules.paragraphs(outline.load_text(case_id, ce_no, "background"))[:1]  # paragraph 1 = the topic basics
    texts = {k: re.sub(r"\[(?:FIGURE|MISSING)\b[^\]]*\]", " ", t)
             for k, t in (("background", " ".join(bg)), ("pea", outline.load_text(case_id, ce_no, "pea")))}
    out, checks = [], 0
    for p, section in choose(sources.search_papers(fl["title"] or project["title"], SEARCH_LIMIT), texts):
        if len(out) == MAX_PAPERS or checks == MAX_CHECKS:
            break
        checks += 1
        if doi_answers(p["doi"]):
            out.append({"text": _cite(p), "section": section, "visit_url": f"https://doi.org/{p['doi']}",
                        "pdf_url": p["oa_pdf"] if p["oa_pdf"].startswith("https://") else None})
    return out


def place(case_id, ce_no):
    """Find the references of one CE and save them in kv `refs:<ce_no>` (runs at the end of draft.draft_ce, like
    figures.place). -> the saved papers [{text, section, visit_url, pdf_url}], newest result replacing the old one.
    Mock mode (no key), a project made only from a transcript subject, a network failure or no clear match: no papers
    and no network call where none is allowed. Never raises, never changes the draft."""
    project = projects.for_ce(case_id, ce_no)
    papers = []
    if project and not project.get("transcript_only") and llm.is_live():
        try:
            papers = _find(case_id, ce_no, project)
        except Exception:  # a network or format problem: the CE is simply written without references
            papers = []
    db.kv_set(case_id, f"refs:{ce_no}", {"project_id": (project or {}).get("id", ""), "papers": papers})
    return papers


def references(case_id, ce_no):
    """For the UI: [{kind, text, section, visit_url, pdf_url}], papers first. kind "paper": a checked reference saved by
    place() (section = background or pea; visit_url = its DOI link; pdf_url = an open-access PDF link the search result
    gave, else None). kind "standard": a code the Fact Sheet names (section "codes"); visit_url is a web SEARCH for that
    text, never a link to the document, so the UI must label it a search; pdf_url is None. [] when there are none."""
    project = projects.for_ce(case_id, ce_no)
    if not project:
        return []
    saved = db.kv_get(case_id, f"refs:{ce_no}") or {}
    papers = (saved.get("papers") or []) if saved.get("project_id") == project["id"] else []
    stds = {}
    for s in facts.get_facts(case_id, ce_no)["fields"]["standards"]:
        stds.setdefault(s.lower(), s)  # no duplicates, first spelling kept
    return ([{"kind": "paper", "text": p["text"], "section": p["section"], "visit_url": p["visit_url"],
              "pdf_url": p.get("pdf_url")} for p in papers]
            + [{"kind": "standard", "text": s, "section": "codes", "visit_url": SEARCH + quote_plus(s), "pdf_url": None}
               for s in stds.values()])


def files_used(case_id, ce_no):
    """For the UI: [{name, supplied, path}], one per client file the project and its Fact Sheet were built from: the
    own files its evidence points to (what each supplied = the evidence notes), the CV when it has an entry for the
    project, the transcript for a project made from a transcript subject. `path` is the stored file, so the UI can
    offer it for download. [] when no project is assigned."""
    project = projects.for_ce(case_id, ce_no)
    if not project:
        return []
    by_id = {f["id"]: f for f in db.list_files(case_id)}
    got = {}  # file id -> what it supplied

    def add(fid, what):
        if fid in by_id:
            notes = got.setdefault(fid, [])
            if what and what not in notes:
                notes.append(what)

    mine, files = facts_fill.sources_of(case_id, project)
    for f in files:
        for e in project.get("evidence") or []:
            if e.get("file_id") == f["id"]:
                add(f["id"], (e.get("note") or "").strip())
    resume = db.list_files(case_id, "resume")[:1]
    if mine and resume:
        add(resume[0]["id"], "Project entry in the CV")
    if project.get("transcript_only"):
        names = {s["name"] for s in project.get("subjects") or []}
        note = "; ".join(e["note"] for e in project.get("evidence") or [] if e.get("note"))
        for ed in (db.kv_get(case_id, "profile", {}) or {}).get("education") or []:
            if names & {str(s.get("name") or "").strip() for s in ed.get("subjects") or []}:
                add(ed.get("file_id"), note)
    return [{"name": by_id[i]["filename"], "supplied": "; ".join(n) or "Named as evidence for this project",
             "path": by_id[i]["path"]} for i, n in got.items()]
