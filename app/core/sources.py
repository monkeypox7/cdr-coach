"""Source library: paper search (OpenAlex, Crossref fallback), source records, open-access PDF download.

No API keys. Requests carry only the search text and a generic User-Agent.
Boundary: a 'paper' can only be added from a search result (found_via openalex/crossref). Nobody can type one in.
"""
import json
import re
from contextlib import closing
from pathlib import Path

import httpx

from . import db, llm

HEADERS = {"User-Agent": "ce-coach-test/0.1"}
TIMEOUT = 15
MAX_PDF = 25 * 1024 * 1024
TYPES = ("paper", "standard", "web", "file")
FOUND_VIA = ("openalex", "crossref")
KINDS = ("journal-article", "proceedings-article", "book-chapter")  # what a result's `kind` can be; "" = anything else


class Results(list):
    """Normalised papers. `.error` holds a plain message when a service failed."""
    error = ""


# ---- search ------------------------------------------------------------------
def _get_json(url, params):
    r = httpx.get(url, params=params, headers=HEADERS, timeout=TIMEOUT, follow_redirects=True)
    r.raise_for_status()
    return r.json()


def _bare_doi(doi):
    return re.sub(r"^(https?://)?(dx\.)?doi\.org/", "", (doi or "").strip(), flags=re.I).lower()


def _authors(names):
    names = [n for n in names if n]
    return ", ".join(names[:8]) + (" et al." if len(names) > 8 else "")


def _paper(title, authors, year, doi, url, oa_pdf, via, kind="", cited_by=0, abstract="", journal="", retracted=False):
    """One normalised result. kind (KINDS or ""), cited_by, abstract words, journal and retracted help the caller
    judge how reliable it is; they are not stored with a source record."""
    doi = _bare_doi(doi)
    return {"title": " ".join((title or "").split()), "authors": authors, "year": year, "doi": doi,
            "url": f"https://doi.org/{doi}" if doi else (url or ""), "oa_pdf": oa_pdf or "", "found_via": via,
            "kind": kind, "cited_by": cited_by or 0, "abstract": abstract, "journal": journal,
            "retracted": bool(retracted)}


def _oa_kind(w):
    """OpenAlex work -> one of KINDS, or "" for preprints, repository copies, datasets, reports and web pages."""
    if w.get("type") == "book-chapter":
        return "book-chapter"
    if w.get("type") not in ("article", "review"):
        return ""
    src = ((w.get("primary_location") or {}).get("source")) or {}
    return {"journal": "journal-article", "conference": "proceedings-article"}.get(src.get("type"), "")


def _openalex(query, limit):
    data = _get_json("https://api.openalex.org/works", {
        "search": query, "per-page": limit,
        "select": "id,doi,title,publication_year,authorships,open_access,best_oa_location,cited_by_count,type,"
                  "is_retracted,primary_location,abstract_inverted_index"})
    out = []
    for w in data.get("results", []):
        loc = w.get("best_oa_location") or {}
        names = [(a.get("author") or {}).get("display_name") for a in w.get("authorships") or []]
        src = ((w.get("primary_location") or {}).get("source")) or {}
        out.append(_paper(w.get("title"), _authors(names), w.get("publication_year"), w.get("doi"),
                          loc.get("landing_page_url") or w.get("id"), loc.get("pdf_url"), "openalex", _oa_kind(w),
                          w.get("cited_by_count"), " ".join(w.get("abstract_inverted_index") or {}),
                          src.get("display_name") or "", w.get("is_retracted")))
    return out


def _crossref(query, limit):
    data = _get_json("https://api.crossref.org/works", {
        "query": query, "rows": limit,
        "select": "DOI,title,author,issued,URL,type,is-referenced-by-count,container-title,abstract"})
    out = []
    for w in data.get("message", {}).get("items", []):
        names = [" ".join(filter(None, [a.get("given"), a.get("family")])) or a.get("name")
                 for a in w.get("author") or []]
        parts = ((w.get("issued") or {}).get("date-parts") or [[None]])[0]
        out.append(_paper((w.get("title") or [""])[0], _authors(names), parts[0] if parts else None,
                          w.get("DOI"), w.get("URL"), "", "crossref", w.get("type") if w.get("type") in KINDS else "",
                          w.get("is-referenced-by-count"), re.sub(r"<[^>]+>", " ", w.get("abstract") or ""),
                          (w.get("container-title") or [""])[0]))
    return out


def search_papers(query, limit=8):
    """OpenAlex first, Crossref when OpenAlex fails or finds nothing. Never raises: failures go to `.error`."""
    out, errors = Results(), []
    if not (query or "").strip():
        return out
    for name, fn in (("OpenAlex", _openalex), ("Crossref", _crossref)):
        try:
            out.extend(p for p in fn(query.strip(), limit) if p["title"])
        except Exception as e:  # network or format failure of one service: try the next one
            errors.append(f"{name} failed ({type(e).__name__})")
        if out:
            break
    if errors:
        out.error = "; ".join(errors) + ("; showing Crossref results." if out else ".")
    return out


def rank_results(case_id, query, results, section):
    """Reorder results by relevance to a CE section. Only reorders: never adds or edits a paper."""
    if len(results) < 2:
        return list(results)
    listing = "\n".join(f"{i}: {r['title']} ({r['year']})" for i, r in enumerate(results))
    prompt = (f"CE section: {section}\nSearch topic: {query}\nPapers:\n{listing}\n\n"
              "Return the paper numbers from most to least useful for this section and topic. "
              "Use only the numbers listed. Use only the facts provided.")
    schema = {"type": "object", "properties": {"order": {"type": "array", "items": {"type": "integer"}}},
              "required": ["order"]}
    got = llm.call("source_rank", prompt, schema=schema, case_id=case_id,
                   mock={"order": list(range(len(results)))}).get("order", [])
    order = [i for i in dict.fromkeys(got) if isinstance(i, int) and 0 <= i < len(results)]
    order += [i for i in range(len(results)) if i not in order]
    return [results[i] for i in order]


# ---- records -----------------------------------------------------------------
def _run(sql, args=()):
    """Run one statement. Returns (rows as dicts, lastrowid)."""
    with closing(db.conn()) as c, c:
        cur = c.execute(sql, args)
        return [dict(r) for r in cur.fetchall()], cur.lastrowid


def _get(source_id):
    rows, _ = _run("SELECT * FROM sources WHERE id=?", (source_id,))
    if not rows:
        raise KeyError(f"source {source_id} not found")
    rows[0]["used_in"] = json.loads(rows[0]["used_in"] or "[]")
    return rows[0]


def list_sources(case_id=None):
    """Sources of one case, or the whole library when case_id is None. `used_in` is a list of {ce, section}."""
    rows, _ = _run("SELECT * FROM sources" + (" WHERE case_id=?" if case_id else "") + " ORDER BY id",
                   (case_id,) if case_id else ())
    for r in rows:
        r["used_in"] = json.loads(r["used_in"] or "[]")
    return rows


def _norm_title(t):
    return re.sub(r"\W+", " ", (t or "").casefold()).strip()


def find_duplicate(case_id, title, doi=""):
    """Id of a source in this case with the same DOI or title, else None."""
    doi, nt = _bare_doi(doi), _norm_title(title)
    for s in list_sources(case_id):
        if (doi and s["doi"] == doi) or _norm_title(s["title"]) == nt:
            return s["id"]
    return None


def add_source(case_id, type, title, authors="", year=None, doi="", url="", found_via="", local_path=""):
    """Add a source and return its id (the existing id when the DOI or title is already in the case).
    Everything is stored unverified. Papers need found_via openalex/crossref and a DOI or URL."""
    title, doi = " ".join((title or "").split()), _bare_doi(doi)
    if type not in TYPES:
        raise ValueError(f"Unknown source type '{type}'. Use one of: {', '.join(TYPES)}.")
    if not title:
        raise ValueError("A source needs a title.")
    if type == "paper":
        if found_via not in FOUND_VIA:
            raise ValueError("A paper must come from an OpenAlex or Crossref search result. Papers cannot be typed in.")
        if not (doi or url):
            raise ValueError("A paper needs a DOI or a URL.")
    else:
        found_via = "manual"
    dup = find_duplicate(case_id, title, doi)
    if dup:
        return dup
    _, sid = _run("INSERT INTO sources(case_id,type,title,authors,year,doi,url,local_path,found_via,retrieved_at) "
                  "VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (case_id, type, title, authors, int(year) if year else None, doi, url, local_path, found_via, db.now()))
    return sid


def verify_source(source_id, by, verified=True):
    """A named person confirms the source exists and says what the CE says it says. verified=False clears it."""
    by = (by or "").strip()
    if verified and not by:
        raise ValueError("Reviewer name is required.")
    _get(source_id)
    _run("UPDATE sources SET verified=?, verified_by=? WHERE id=?", (int(verified), by if verified else None, source_id))


def _save_usage(source_id, used):
    _run("UPDATE sources SET used_in=? WHERE id=?", (json.dumps(used), source_id))


def link_usage(source_id, ce_no, section):
    used, entry = _get(source_id)["used_in"], {"ce": int(ce_no), "section": section}
    if entry not in used:
        _save_usage(source_id, used + [entry])


def unlink_usage(source_id, ce_no, section):
    entry = {"ce": int(ce_no), "section": section}
    _save_usage(source_id, [u for u in _get(source_id)["used_in"] if u != entry])


def remove_source(source_id):
    """Delete the record and its saved file (only files inside data/)."""
    s = _get(source_id)
    p = Path(s["local_path"] or "")
    if s["local_path"] and p.is_file() and p.resolve().is_relative_to(db.DATA.resolve()):
        p.unlink()
    _run("DELETE FROM sources WHERE id=?", (source_id,))


# ---- files -------------------------------------------------------------------
def save_file(case_id, filename, data: bytes):
    """Save bytes into data/cases/<case>/sources/ and return the path."""
    safe = re.sub(r"[^A-Za-z0-9._ -]", "_", filename) or "file"
    folder = db.case_dir(case_id) / "sources"
    folder.mkdir(exist_ok=True)
    path, n = folder / safe, 1
    while path.exists():
        path = folder / f"{Path(safe).stem}__{n}{Path(safe).suffix}"
        n += 1
    path.write_bytes(data)
    return str(path)


def _oa_pdf_for(doi):
    try:
        w = _get_json(f"https://api.openalex.org/works/doi:{doi}", {"select": "best_oa_location"})
        return (w.get("best_oa_location") or {}).get("pdf_url") or ""
    except Exception:  # lookup failed: treat as no open PDF known
        return ""


def download_oa_pdf(source_id, pdf_url=""):
    """Save the open-access PDF of a paper into the case sources folder. Returns the path, or None.
    The URL comes from the search result, or from an OpenAlex lookup by DOI. Must be a real PDF, max 25 MB."""
    s = _get(source_id)
    if s["type"] != "paper":
        return None
    if s["local_path"] and Path(s["local_path"]).is_file():
        return s["local_path"]
    pdf_url = pdf_url or (_oa_pdf_for(s["doi"]) if s["doi"] else "")
    if not pdf_url:
        return None
    data = bytearray()
    try:
        with httpx.stream("GET", pdf_url, headers=HEADERS, timeout=TIMEOUT, follow_redirects=True) as r:
            r.raise_for_status()
            if "pdf" not in r.headers.get("content-type", "").lower():
                return None
            for chunk in r.iter_bytes():
                data += chunk
                if len(data) > MAX_PDF:
                    return None
    except httpx.HTTPError:
        return None
    if not data.startswith(b"%PDF"):
        return None
    name = re.sub(r"[^a-z0-9]+", "-", s["title"].lower()).strip("-")[:60] or "paper"
    path = save_file(s["case_id"], f"{name}.pdf", bytes(data))
    _run("UPDATE sources SET local_path=? WHERE id=?", (path, source_id))
    return path
