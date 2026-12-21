"""Sources: parsing, fallback, validation, dedupe, usage links, verify, PDF download. Synthetic data, no network."""
import httpx
import pytest

from core import db, llm, sources


@pytest.fixture
def case(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setattr(llm, "is_live", lambda: False)
    return db.create_case("TS-0001")


class FakeResp:
    def __init__(self, payload=None, status=200):
        self.payload, self.status = payload, status

    def raise_for_status(self):
        if self.status >= 400:
            raise httpx.HTTPStatusError("bad", request=httpx.Request("GET", "http://x"), response=self)

    def json(self):
        return self.payload


OPENALEX = {"results": [
    {"id": "https://openalex.org/W1", "doi": "https://doi.org/10.1000/ABC", "title": "Fake tensile study",
     "publication_year": 2020, "authorships": [{"author": {"display_name": "A One"}}, {"author": {"display_name": "B Two"}}],
     "open_access": {"is_oa": True},
     "best_oa_location": {"pdf_url": "http://example.test/a.pdf", "landing_page_url": "http://example.test/a"}},
    {"id": "https://openalex.org/W2", "doi": None, "title": "No doi paper", "publication_year": None,
     "authorships": [], "best_oa_location": None},
    {"id": "https://openalex.org/W3", "doi": None, "title": None, "authorships": []},
]}
CROSSREF = {"message": {"items": [
    {"DOI": "10.2000/xyz", "title": ["Fake crossref paper"], "URL": "http://dx.doi.org/10.2000/xyz",
     "author": [{"given": "C", "family": "Three"}, {"name": "Some Org"}], "issued": {"date-parts": [[2019, 5]]}},
    {"DOI": "10.2000/none", "title": [], "issued": {"date-parts": [[None]]}},
]}}


def fake_get(payloads):
    """payloads: dict url-substring -> FakeResp or Exception."""
    def get(url, **kw):
        assert kw["headers"]["User-Agent"] == "ce-coach-test/0.1"
        for key, val in payloads.items():
            if key in url:
                if isinstance(val, Exception):
                    raise val
                return val
        raise AssertionError(url)
    return get


def test_openalex_parse(monkeypatch):
    monkeypatch.setattr(sources.httpx, "get", fake_get({"openalex": FakeResp(OPENALEX)}))
    res = sources.search_papers("tensile test")
    assert [p["title"] for p in res] == ["Fake tensile study", "No doi paper"]  # untitled result dropped
    p = res[0]
    assert p["authors"] == "A One, B Two" and p["year"] == 2020 and p["doi"] == "10.1000/abc"
    assert p["url"] == "https://doi.org/10.1000/abc" and p["oa_pdf"] == "http://example.test/a.pdf"
    assert p["found_via"] == "openalex" and res.error == ""
    assert res[1]["url"] == "https://openalex.org/W2" and res[1]["oa_pdf"] == ""


def test_crossref_fallback_when_openalex_fails(monkeypatch):
    monkeypatch.setattr(sources.httpx, "get", fake_get({"openalex": httpx.ConnectTimeout("t"), "crossref": FakeResp(CROSSREF)}))
    res = sources.search_papers("x")
    assert len(res) == 1 and res[0]["found_via"] == "crossref"
    assert res[0]["authors"] == "C Three, Some Org" and res[0]["year"] == 2019 and res[0]["doi"] == "10.2000/xyz"
    assert "OpenAlex failed" in res.error


def test_crossref_fallback_when_openalex_empty(monkeypatch):
    monkeypatch.setattr(sources.httpx, "get", fake_get({"openalex": FakeResp({"results": []}), "crossref": FakeResp(CROSSREF)}))
    res = sources.search_papers("x")
    assert [p["found_via"] for p in res] == ["crossref"] and res.error == ""


def test_both_fail_gives_empty_list_and_message(monkeypatch):
    monkeypatch.setattr(sources.httpx, "get", fake_get({"openalex": FakeResp(status=500), "crossref": httpx.ConnectError("n")}))
    res = sources.search_papers("x")
    assert res == [] and "OpenAlex failed" in res.error and "Crossref failed" in res.error
    assert sources.search_papers("   ") == []


def test_paper_needs_search_origin_and_link(case):
    with pytest.raises(ValueError):
        sources.add_source(case, "paper", "Invented paper", doi="10.1/x")
    with pytest.raises(ValueError):
        sources.add_source(case, "paper", "Invented paper", doi="10.1/x", found_via="manual")
    with pytest.raises(ValueError):
        sources.add_source(case, "paper", "Paper without link", found_via="openalex")
    with pytest.raises(ValueError):
        sources.add_source(case, "book", "Odd type")
    with pytest.raises(ValueError):
        sources.add_source(case, "standard", "  ")
    assert sources.list_sources(case) == []


def test_add_and_dedupe(case):
    a = sources.add_source(case, "paper", "Fake tensile study", "A One", 2020, doi="https://doi.org/10.1000/ABC", found_via="openalex")
    assert sources.add_source(case, "paper", "Other title", doi="10.1000/abc", found_via="crossref") == a  # same DOI
    assert sources.add_source(case, "paper", "FAKE  tensile study!", url="http://u", found_via="crossref") == a  # same title
    s = sources.add_source(case, "standard", "IS 1239 (Part 1)", found_via="openalex")
    assert s != a
    row = sources.list_sources(case)[1]
    assert row["found_via"] == "manual" and row["verified"] == 0 and row["used_in"] == []
    other = db.create_case("TS-0002")
    assert sources.add_source(other, "paper", "Fake tensile study", doi="10.1000/abc", found_via="openalex") not in (a, s)
    assert len(sources.list_sources(case)) == 2 and len(sources.list_sources()) == 3


def test_usage_and_verify(case):
    sid = sources.add_source(case, "standard", "ISO 6892-1")
    sources.link_usage(sid, 1, "codes")
    sources.link_usage(sid, "1", "codes")  # duplicate
    sources.link_usage(sid, 2, "pea")
    assert sources.list_sources(case)[0]["used_in"] == [{"ce": 1, "section": "codes"}, {"ce": 2, "section": "pea"}]
    sources.unlink_usage(sid, 1, "codes")
    assert sources.list_sources(case)[0]["used_in"] == [{"ce": 2, "section": "pea"}]
    with pytest.raises(ValueError):
        sources.verify_source(sid, " ")
    sources.verify_source(sid, "Sabin")
    row = sources.list_sources(case)[0]
    assert row["verified"] == 1 and row["verified_by"] == "Sabin"
    sources.verify_source(sid, "", verified=False)
    assert sources.list_sources(case)[0]["verified"] == 0
    with pytest.raises(KeyError):
        sources.verify_source(999, "x")


def test_remove_deletes_record_and_file(case):
    path = sources.save_file(case, "my spec.pdf", b"data")
    sid = sources.add_source(case, "file", "My spec", local_path=path)
    assert path.startswith(str(db.case_dir(case))) and "sources" in path
    sources.remove_source(sid)
    assert sources.list_sources(case) == [] and not __import__("pathlib").Path(path).exists()


class FakeStream:
    def __init__(self, body, ctype="application/pdf"):
        self.body, self.headers = body, {"content-type": ctype}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def raise_for_status(self):
        pass

    def iter_bytes(self):
        yield self.body


def test_download_oa_pdf(case, monkeypatch):
    sid = sources.add_source(case, "paper", "Fake tensile study", doi="10.1000/abc", found_via="openalex")
    monkeypatch.setattr(sources.httpx, "stream", lambda *a, **k: FakeStream(b"%PDF-1.4 fake"))
    path = sources.download_oa_pdf(sid, "http://example.test/a.pdf")
    assert path and path.endswith("fake-tensile-study.pdf") and open(path, "rb").read() == b"%PDF-1.4 fake"
    assert sources.list_sources(case)[0]["local_path"] == path
    assert sources.download_oa_pdf(sid, "http://example.test/a.pdf") == path  # already saved


def test_download_oa_pdf_refusals(case, monkeypatch):
    sid = sources.add_source(case, "paper", "Fake tensile study", doi="10.1000/abc", found_via="openalex")
    monkeypatch.setattr(sources.httpx, "stream", lambda *a, **k: FakeStream(b"<html>", "text/html"))
    assert sources.download_oa_pdf(sid, "http://example.test/a") is None  # not a pdf content-type
    monkeypatch.setattr(sources.httpx, "stream", lambda *a, **k: FakeStream(b"not a pdf"))
    assert sources.download_oa_pdf(sid, "http://example.test/a") is None  # no %PDF header
    monkeypatch.setattr(sources, "MAX_PDF", 5)
    monkeypatch.setattr(sources.httpx, "stream", lambda *a, **k: FakeStream(b"%PDF-1.4 too big"))
    assert sources.download_oa_pdf(sid, "http://example.test/a") is None  # over the size limit
    monkeypatch.setattr(sources.httpx, "get", fake_get({"openalex": FakeResp({"best_oa_location": None})}))
    assert sources.download_oa_pdf(sid) is None  # no open PDF known
    std = sources.add_source(case, "standard", "IS 1239")
    assert sources.download_oa_pdf(std, "http://example.test/a.pdf") is None  # only papers
    assert sources.list_sources(case)[0]["local_path"] in ("", None)


def test_rank_results_mock_and_bad_order(case, monkeypatch):
    res = [{"title": f"P{i}", "year": 2000 + i} for i in range(3)]
    assert sources.rank_results(case, "q", res, "pea") == res  # offline mock keeps original order
    monkeypatch.setattr(llm, "call", lambda *a, **k: {"order": [2, 2, 9, -1, 0]})
    assert [r["title"] for r in sources.rank_results(case, "q", res, "pea")] == ["P2", "P0", "P1"]
    assert sources.rank_results(case, "q", res[:1], "pea") == res[:1]


def test_results_carry_what_a_caller_needs_to_judge_them(monkeypatch):
    def w(typ, src, **kw):
        return {"id": "https://openalex.org/W9", "doi": "https://doi.org/10.1/x", "title": f"T {typ} {src}",
                "type": typ, "primary_location": {"source": {"type": src, "display_name": "Fake Journal"}}, **kw}
    works = [w("article", "journal", cited_by_count=42, is_retracted=False,
               abstract_inverted_index={"pump": [0], "flow": [1]}),
             w("article", "conference"), w("review", "journal"), w("book-chapter", "book series"),
             w("article", "repository"), w("preprint", "repository"), w("dataset", "journal"),
             {"id": "https://openalex.org/W8", "title": "No location", "type": "article", "primary_location": None,
              "is_retracted": True}]
    seen = {}

    def get(url, **kw):
        seen.update(kw["params"])
        return FakeResp({"results": works})
    monkeypatch.setattr(sources.httpx, "get", get)
    res = sources.search_papers("x")
    assert [p["kind"] for p in res] == ["journal-article", "proceedings-article", "journal-article", "book-chapter",
                                        "", "", "", ""]
    assert res[0]["cited_by"] == 42 and res[0]["abstract"] == "pump flow" and res[0]["journal"] == "Fake Journal"
    assert res[0]["retracted"] is False and res[-1]["retracted"] is True and res[-1]["journal"] == ""
    assert all(k in seen["select"] for k in ("cited_by_count", "type", "is_retracted", "primary_location",
                                            "abstract_inverted_index"))


def test_crossref_results_carry_type_citations_and_journal(monkeypatch):
    items = [{"DOI": "10.2/a", "title": ["A"], "type": "journal-article", "is-referenced-by-count": 7,
              "container-title": ["Fake Journal"], "abstract": "<jats:p>Pump <b>flow</b></jats:p>"},
             {"DOI": "10.2/b", "title": ["B"], "type": "posted-content"}]
    monkeypatch.setattr(sources.httpx, "get", fake_get({"openalex": FakeResp({"results": []}),
                                                        "crossref": FakeResp({"message": {"items": items}})}))
    a, b = sources.search_papers("x")
    assert (a["kind"], a["cited_by"], a["journal"]) == ("journal-article", 7, "Fake Journal")
    assert a["abstract"].split() == ["Pump", "flow"] and a["retracted"] is False
    assert (b["kind"], b["cited_by"], b["journal"], b["abstract"]) == ("", 0, "", "")
