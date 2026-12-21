"""Sources shown in the app per CE: the client's own files used, and valid references. Synthetic fake client only.
No live network: every HTTP call is replaced. The draft text and the Word file never change."""
import httpx
import pytest
from docx import Document

from core import db, draft, export, facts, llm, outline, projects, refs, rules, sources

BG = ("The centrifugal pump impeller turns shaft power into fluid energy. The impeller shape sets the flow and head.\n\n"
      "In this project, the following works were carried out: sizing and checking.")
PEA = "I sized the impeller from the duty point of the centrifugal pump. I ran a flow check on the volute."


def work(title, doi="10.1000/a", cited=5, typ="article", src="journal", year=2020, pdf=None, retracted=False,
         abstract=""):
    return {"id": "https://openalex.org/W9", "doi": f"https://doi.org/{doi}" if doi else None, "title": title,
            "publication_year": year, "authorships": [{"author": {"display_name": "A One"}}], "cited_by_count": cited,
            "type": typ, "is_retracted": retracted,
            "primary_location": {"source": {"type": src, "display_name": "Journal of Fake Studies"}},
            "best_oa_location": {"pdf_url": pdf, "landing_page_url": "https://x.test"} if pdf else None,
            "abstract_inverted_index": {w: [i] for i, w in enumerate(abstract.split())} or None}


class Resp:
    def __init__(self, payload=None, status=302):
        self.payload, self.status_code = payload, status

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()
    c = db.create_case("TS-0001")
    ids = [projects.add_manual_candidate(c, f"Fake pump project {i}", "told", "client said so", "academic")["id"]
           for i in (1, 2, 3)]
    projects.assign(c, {1: ids[0], 2: ids[1], 3: ids[2]})
    facts.save_facts(c, 1, {"fields": {"title": "Design of a centrifugal pump impeller", "team": "solo",
                                       "standards": ["IS 5120: Technical requirements for pumps", "ISO 9906"]},
                            "qa": []})
    outline.save_text(c, 1, "background", BG)
    outline.save_text(c, 1, "pea", PEA)
    return c


@pytest.fixture
def net(monkeypatch):
    """Live mode with fake HTTP. Returns the list of URLs asked."""
    monkeypatch.setattr(llm, "is_live", lambda: True)
    asked = []

    def install(works, head=302):
        monkeypatch.setattr(sources.httpx, "get", lambda url, **kw: asked.append(url) or Resp({"results": works}))
        monkeypatch.setattr(refs.httpx, "head", lambda url, **kw: asked.append(url) or Resp(status=head(url) if callable(head) else head))
    install.asked = asked
    return install


# ---- pure rules --------------------------------------------------------------
def paper(**kw):
    return {"title": "Flow in a centrifugal pump impeller", "authors": "A One", "year": 2020, "doi": "10.1000/a",
            "kind": "journal-article", "retracted": False, "cited_by": 3, "abstract": "", **kw}


def test_reliable_needs_title_authors_year_doi_a_real_type_and_no_retraction():
    assert refs.reliable(paper())
    for bad in ({"title": ""}, {"authors": ""}, {"year": None}, {"doi": ""}, {"kind": ""}, {"retracted": True}):
        assert not refs.reliable(paper(**bad))
    assert all(refs.reliable(paper(kind=k)) for k in sources.KINDS)


def test_fits_needs_clear_distinctive_words_from_title_and_abstract():
    text = "The centrifugal pump impeller sets the flow and the head of the pump."
    assert refs.fits(paper(), text)                                         # centrifugal, pump, impeller, flow
    assert not refs.fits(paper(title="Flow in a heat exchanger"), text)     # one title word only
    assert not refs.fits(paper(title="Design and analysis of the system"), text)   # generic words do not count
    assert not refs.fits(paper(title="Pump noise study"), "The pump was loud.")    # 1 title word
    assert refs.fits(paper(title="Impeller flow", abstract="centrifugal pumps lose efficiency"), text)  # 2 title, 4 all
    assert not refs.fits(paper(title="Impeller flow", abstract="rubber seals"), text)                  # only 2 in all
    assert not refs.fits(paper(title="Impeller wear", abstract="centrifugal pumps lose efficiency"), text)  # 1 in title
    assert refs.fits(paper(title="Centrifugal pumps and impellers"), text)  # plurals match


def test_choose_drops_unreliable_duplicates_and_unmatched_and_prefers_citations():
    texts = {"background": "centrifugal pump impeller basics", "pea": "I checked the impeller of the pump."}
    res = [paper(title="Centrifugal pump impeller wear", doi="10.1/low", cited_by=2),
           paper(title="Centrifugal pump impeller flow", doi="10.1/high", cited_by=90),
           paper(title="Centrifugal pump impeller flow", doi="10.1/dupe", cited_by=1),          # same title
           paper(title="Impeller pump design wear", doi="10.1/high", cited_by=50),              # same DOI
           paper(title="Centrifugal pump impeller preprint", doi="10.1/pre", kind=""),
           paper(title="Wind turbine blade fatigue", doi="10.1/off", cited_by=500)]
    got = refs.choose(res, texts)
    assert [p["doi"] for p, _ in got] == ["10.1/high", "10.1/low"]
    assert refs.choose(res, {"background": "", "pea": ""}) == []
    # the section with the most shared words wins; a tie goes to Background
    assert refs.choose([paper()], {"background": "pump impeller centrifugal flow", "pea": "impeller"})[0][1] == "background"
    assert refs.choose([paper()], {"background": "pump impeller centrifugal", "pea": "pump impeller centrifugal"})[0][1] == "background"
    assert refs.choose([paper()], {"background": "impeller", "pea": "pump impeller centrifugal flow"})[0][1] == "pea"


def test_doi_answers_only_for_a_redirect_or_page_and_never_raises(monkeypatch):
    seen = {}

    def head(url, **kw):
        seen.update(url=url, **kw)
        return Resp(status=code[0])
    monkeypatch.setattr(refs.httpx, "head", head)
    code = [302]
    assert refs.doi_answers("10.1000/a") and seen["url"] == "https://doi.org/10.1000/a"
    assert seen["timeout"] == refs.DOI_TIMEOUT and seen["follow_redirects"] is False
    code[0] = 200
    assert refs.doi_answers("10.1000/a")
    for bad in (404, 500, 403):
        code[0] = bad
        assert not refs.doi_answers("10.1000/a")

    def boom(*a, **k):
        raise httpx.ConnectTimeout("t")
    monkeypatch.setattr(refs.httpx, "head", boom)
    assert not refs.doi_answers("10.1000/a")


# ---- place: live with fake HTTP ------------------------------------------------
def test_place_keeps_only_checked_matching_papers_a_few_at_most(cid, net):
    net([work("Centrifugal pump impeller flow", "10.1/a", 90, pdf="https://oa.test/a.pdf"),
         work("Centrifugal pump impeller wear", "10.1/dead", 80),
         work("Centrifugal pump impeller cavitation", "10.1/c", 70, pdf="http://oa.test/c.pdf"),
         work("Impeller pump efficiency with the volute", "10.1/d", 60),
         work("Centrifugal impeller pump noise", "10.1/e", 50),
         work("Wind turbine blade fatigue", "10.1/off", 900),
         work("Centrifugal pump impeller on a preprint server", "10.1/pp", 500, typ="preprint", src="repository"),
         work("Centrifugal pump impeller, retracted", "10.1/r", 400, retracted=True)],
        head=lambda url: 404 if url.endswith("/dead") else 302)
    before = {k: outline.load_text(cid, 1, k) for k in rules.KEYS}
    papers = refs.place(cid, 1)
    assert refs.MAX_PAPERS == 3 and [p["visit_url"] for p in papers] == [
        "https://doi.org/10.1/a", "https://doi.org/10.1/c", "https://doi.org/10.1/d"]   # the dead DOI is not shown
    assert papers[0]["pdf_url"] == "https://oa.test/a.pdf" and papers[1]["pdf_url"] is None  # https only, optional
    assert papers[0]["section"] in ("background", "pea")
    assert papers[0]["text"] == "A One (2020). Centrifugal pump impeller flow. Journal of Fake Studies."
    got = refs.references(cid, 1)
    assert [r["kind"] for r in got] == ["paper"] * 3 + ["standard"] * 2
    assert set(got[0]) == {"kind", "text", "section", "visit_url", "pdf_url"}
    assert {k: outline.load_text(cid, 1, k) for k in rules.KEYS} == before      # the draft text is never touched
    pdfs = [u for u in net.asked if u.endswith(".pdf")]
    assert pdfs == []                                                           # nothing is fetched or saved


def test_place_checks_at_most_a_few_doi_links(cid, net):
    net([work(f"Centrifugal pump impeller flow {chr(97 + i)}", f"10.1/{i}", 100 - i) for i in range(8)], head=404)
    assert refs.place(cid, 1) == [] and len([u for u in net.asked if "doi.org" in u]) == refs.MAX_CHECKS


def test_place_drops_a_paper_with_no_clear_match(cid, net):
    net([work("Wind turbine blade fatigue", "10.1/off", 900), work("Pump", "10.1/one", 5)])
    assert refs.place(cid, 1) == []
    assert not any("doi.org" in u for u in net.asked)                         # no match: no link is even checked


def test_place_in_mock_mode_makes_no_call_and_still_lists_fact_sheet_standards(cid, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("no network call in mock mode")
    monkeypatch.setattr(sources.httpx, "get", boom)
    monkeypatch.setattr(refs.httpx, "head", boom)
    assert refs.place(cid, 1) == []
    assert [r["kind"] for r in refs.references(cid, 1)] == ["standard", "standard"]


def test_place_survives_a_network_failure_and_the_draft_is_the_same(cid, monkeypatch):
    facts.attest(cid, 1, "Test Client One")
    plain = draft.draft_ce(cid, 1, overwrite=True)["sections"]                   # mock mode: no references at all
    monkeypatch.setattr(llm, "is_live", lambda: True)
    monkeypatch.setattr(llm, "call", lambda step, prompt, **k: k["mock"]())      # the model part stays offline

    def down(*a, **k):
        raise httpx.ConnectError("no network")
    monkeypatch.setattr(sources.httpx, "get", down)
    monkeypatch.setattr(refs.httpx, "head", down)
    live = draft.draft_ce(cid, 1, overwrite=True)["sections"]
    assert live == plain and [r["kind"] for r in refs.references(cid, 1)] == ["standard", "standard"]
    monkeypatch.setattr(refs, "_find", lambda *a: 1 / 0)                         # any bug inside is swallowed too
    assert refs.place(cid, 1) == []


def test_a_project_made_only_from_a_transcript_subject_searches_nothing(cid, net):
    net([work("Centrifugal pump impeller flow", "10.1/a", 90)])
    plist = projects.load(cid)
    plist[0]["transcript_only"] = True
    db.kv_set(cid, "projects", plist)
    assert refs.place(cid, 1) == [] and net.asked == []


def test_saved_papers_belong_to_the_project_now_assigned(cid, net):
    net([work("Centrifugal pump impeller flow", "10.1/a", 90)])
    assert len(refs.place(cid, 1)) == 1 and len([r for r in refs.references(cid, 1) if r["kind"] == "paper"]) == 1
    ids = [p["id"] for p in projects.load(cid)]
    projects.assign(cid, {1: ids[1], 2: ids[0], 3: ids[2]})                      # another project is now CE 1
    assert refs.references(cid, 1) == []                                         # no paper and no standard carried over


def test_export_and_review_flags_do_not_know_about_references(cid, net):
    net([work("Centrifugal pump impeller flow", "10.1/a", 90)])
    refs.place(cid, 1)
    text = "\n".join(p.text for p in Document(str(export.export_ce(cid, 1))).paragraphs)
    assert "doi.org" not in text and "Centrifugal pump impeller flow" not in text and "References" not in text
    assert "[1]" not in text


# ---- standards ------------------------------------------------------------------
def test_standards_come_from_the_fact_sheet_with_a_search_link_only(cid):
    got = [r for r in refs.references(cid, 1) if r["kind"] == "standard"]
    assert [r["text"] for r in got] == ["IS 5120: Technical requirements for pumps", "ISO 9906"]
    assert got[0]["section"] == "codes" and got[0]["pdf_url"] is None
    assert got[0]["visit_url"] == "https://www.google.com/search?q=IS+5120%3A+Technical+requirements+for+pumps"
    facts.save_facts(cid, 1, {"fields": {"title": "T", "standards": ["ISO 9906", "iso 9906", "  "]}, "qa": []})
    assert [r["text"] for r in refs.references(cid, 1)] == ["ISO 9906"]          # no duplicates, no blanks
    facts.save_facts(cid, 1, {"fields": {"title": "T"}, "qa": []})
    assert refs.references(cid, 1) == []                                         # none named: none shown
    assert refs.references(cid, 3) == []                                         # a CE with an empty Fact Sheet


# ---- the client's own files used -----------------------------------------------
def test_files_used_lists_the_client_files_the_project_and_facts_came_from(cid):
    a = db.add_file(cid, "project", "pump_report.txt", b"x", "text/plain")
    b = db.add_file(cid, "project", "other.txt", b"x", "text/plain")
    cv = db.add_file(cid, "resume", "cv.txt", b"x", "text/plain")
    tr = db.add_file(cid, "transcript", "transcript.txt", b"x", "text/plain")
    db.kv_set(cid, "profile", {
        "education": [{"file_id": tr["id"], "subjects": [{"semester": 7, "name": "Heat Transfer"}]}],
        "cv": {"projects_mentioned": [{"title": "Fake pump project 1", "description": "d"}]}})
    plist = projects.load(cid)
    plist[0]["evidence"] = [{"file_id": a["id"], "note": "Report on the pump"},
                            {"file_id": a["id"], "note": "Section 2 has the duty point"},
                            {"file_id": 999, "note": "a file that is not this client's"},
                            {"file_id": None, "note": "told by the client"}, {"file_id": b["id"], "note": ""}]
    db.kv_set(cid, "projects", plist)
    got = refs.files_used(cid, 1)
    assert [g["name"] for g in got] == ["pump_report.txt", "other.txt", "cv.txt"]
    assert set(got[0]) == {"name", "supplied", "path"} and got[0]["path"] == a["path"]
    assert got[0]["supplied"] == "Report on the pump; Section 2 has the duty point"
    assert got[1]["supplied"] and got[2]["supplied"].startswith("Project entry in the CV")
    assert all("999" not in g["supplied"] and "transcript" not in g["name"] for g in got)
    assert refs.files_used(cid, 2) == []                                         # no file, and the CV names another project


def test_files_used_for_a_transcript_subject_project_names_the_transcript(cid):
    tr = db.add_file(cid, "transcript", "transcript.txt", b"x", "text/plain")
    db.kv_set(cid, "profile", {"education": [{"file_id": tr["id"], "subjects": [
        {"semester": 7, "name": "Heat Transfer"}, {"semester": 1, "name": "Drawing"}]}]})
    plist = projects.load(cid)
    plist[0].update(transcript_only=True, subjects=[{"name": "Heat Transfer", "semester": 7}],
                    evidence=[{"file_id": None, "note": "Transcript entry: Heat Transfer, semester 7"}])
    db.kv_set(cid, "projects", plist)
    got = refs.files_used(cid, 1)
    assert [(g["name"], g["supplied"]) for g in got] == [
        ("transcript.txt", "Transcript entry: Heat Transfer, semester 7")]
    projects.assign(cid, {1: "", 2: "", 3: ""})
    assert refs.files_used(cid, 1) == []                                         # no project, no files
