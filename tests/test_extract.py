"""extract.py tests. SYNTHETIC fake client only; the real data/ folder is never touched."""
import copy
import sys
from pathlib import Path

import pytest
from pypdf import PdfWriter

sys.path.insert(0, str(Path(__file__).parent / "fixtures"))
import make_fixtures  # noqa: E402

from core import db, extract, llm  # noqa: E402


@pytest.fixture(scope="module")
def fx(tmp_path_factory):
    return make_fixtures.make(tmp_path_factory.mktemp("fixtures"))


@pytest.fixture
def tmpdb(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path / "data")
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "data" / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()


def case_with_files(fx, **slots):
    cid = db.create_case("TS-0001")
    for slot, name in slots.items():
        db.add_file(cid, slot, name, (fx / name).read_bytes())
    return cid


def demo_profile(fx, tmpdb):
    cid = case_with_files(fx, transcript="transcript.docx", resume="cv.docx", letter="reference_letter.docx")
    return extract.build_profile(cid)


def msgs(flags, level=None):
    return [f["message"] for f in flags if level in (None, f["level"])]


# ---- file_text ----------------------------------------------------------------
def test_docx_has_header_paragraphs_and_tables(fx):
    r = extract.file_text(fx / "transcript.docx")
    assert not r["scanned"]
    assert "Sample Institute of Technology" in r["text"]  # section header
    assert "Heat Transfer | 3 |" in r["text"]  # table row


def test_txt(fx):
    r = extract.file_text(fx / "final_year_project_notes.txt")
    assert "Heat Exchanger" in r["text"] and r["pages"] == [r["text"]] and not r["scanned"]


def test_pdf_text_layer(fx):
    r = extract.file_text(fx / "transcript.pdf")
    assert not r["scanned"] and len(r["pages"]) == 1
    assert "Mechanical Vibration" in r["text"]


def test_pdf_without_text_is_scanned(tmp_path):
    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    w.write(tmp_path / "scan.pdf")
    assert extract.file_text(tmp_path / "scan.pdf")["scanned"]


def test_image_is_scanned(tmp_path):
    (tmp_path / "x.png").write_bytes(b"not really a png")
    assert extract.file_text(tmp_path / "x.png") == {"text": "", "pages": [], "scanned": True}


def test_fixture_letter_has_no_pay_rate_or_stamp(fx):
    text = extract.file_text(fx / "reference_letter.docx")["text"].lower()
    assert "salary" not in text and "stamp" not in text and "per month" not in text
    assert "hari.sample@" in text


# ---- cross_check --------------------------------------------------------------
def test_demo_profile_flags_only_the_planted_letter_gaps(fx, tmpdb):
    flags = demo_profile(fx, tmpdb)["flags"]
    assert msgs(flags, "error") == []
    assert sorted(msgs(flags)) == sorted([
        "Letter 1 (Sample Machine Works Pvt. Ltd.): pay rate missing",
        "Letter 1 (Sample Machine Works Pvt. Ltd.): company stamp (if the employer uses one) missing"])


def test_cv_university_differs_from_transcript(fx, tmpdb):
    p = demo_profile(fx, tmpdb)
    p["cv"]["education_claimed"] = ["Bachelor of Engineering, Other University of Science, 2016-2020"]
    errors = msgs(extract.cross_check(p), "error")
    assert len(errors) == 1 and "Other University of Science" in errors[0]


def test_cv_year_differs_from_transcript(fx, tmpdb):
    p = demo_profile(fx, tmpdb)
    p["cv"]["education_claimed"] = ["Bachelor of Engineering, Sample Institute of Technology, 2015-2020"]
    assert any("differ from the transcript (2016-2020)" in m for m in msgs(extract.cross_check(p), "warn"))


def test_employment_overlap(fx, tmpdb):
    p = demo_profile(fx, tmpdb)
    p["cv"]["employment"].append({"employer": "Second Firm", "title": "Engineer", "start": "2022-06",
                                  "end": "present", "duties": []})
    assert any(m.startswith("Employment overlaps") for m in msgs(extract.cross_check(p), "warn"))


def test_letter_outside_employment_period(fx, tmpdb):
    p = demo_profile(fx, tmpdb)
    p["letters"][0]["start"] = "2019-01-01"
    assert any("outside the CV employment period" in m for m in msgs(extract.cross_check(p), "error"))
    p["letters"][0].update(start="2020-09-01", end="2024-05-31")
    assert any("outside the CV employment period" in m for m in msgs(extract.cross_check(p), "error"))


def test_letter_employer_missing_from_cv(fx, tmpdb):
    p = demo_profile(fx, tmpdb)
    p["letters"][0]["employer"] = "Unrelated Works"
    assert any("not in the CV employment list" in m for m in msgs(extract.cross_check(p), "warn"))


def test_missing_semesters_and_counts(fx, tmpdb):
    p = demo_profile(fx, tmpdb)
    e = p["education"][0]
    e["subjects"] = [s for s in e["subjects"] if s["semester"] not in (3, 4)]
    out = msgs(extract.cross_check(p), "warn")
    assert any("no subjects for semester 3, 4 of 8" in m for m in out)
    e["subjects"] = e["subjects"][:5]
    assert any("only 5 subjects for 8 semesters" in m for m in msgs(extract.cross_check(p)))
    e["total_semesters"] = None
    assert any("number of semesters not found" in m for m in msgs(extract.cross_check(p)))


def test_unknown_letter_item_is_not_a_hard_miss(fx, tmpdb):
    p = copy.deepcopy(demo_profile(fx, tmpdb))
    p["letters"][0]["checklist"]["stamp"] = None
    assert any("stamp (if the employer uses one) could not be confirmed" in m for m in msgs(extract.cross_check(p)))


def test_cross_check_on_empty_profile():
    assert extract.cross_check({}) == []


# ---- build_profile ------------------------------------------------------------
def test_build_profile_mock_saves_to_tmp_db(fx, tmpdb):
    cid = case_with_files(fx, transcript="transcript.docx", resume="cv.docx", letter="reference_letter.docx")
    p = extract.build_profile(cid)
    assert p["mock"] is True and p["confirmed"] is False
    e = p["education"][0]
    assert e["university"] == "Sample Institute of Technology" and len(e["subjects"]) == 40
    assert e["file_id"] == db.list_files(cid, "transcript")[0]["id"]
    assert e["source"] == {"file": "transcript.docx", "page": 1}
    assert len(p["cv"]["employment"]) == 1 and len(p["cv"]["employment"][0]["duties"]) == 5
    assert p["letters"][0]["checklist"]["pay_rate"] is False and p["letters"][0]["checklist"]["five_duties"] is True
    assert db.kv_get(cid, "profile") == p


def test_build_profile_without_files_is_empty_not_invented(tmpdb):
    p = extract.build_profile(db.create_case("TS-0002"))
    assert p["education"] == [] and p["letters"] == [] and p["cv"]["employment"] == []


def test_failed_file_is_flagged_and_others_survive(fx, tmpdb, monkeypatch):
    cid = case_with_files(fx, transcript="transcript.docx", resume="cv.docx")
    real = llm.call

    def flaky(step, *a, **kw):
        if step == "extract_transcript":
            raise RuntimeError("boom")
        return real(step, *a, **kw)

    monkeypatch.setattr(llm, "call", flaky)
    p = extract.build_profile(cid)
    assert p["education"] == [] and len(p["cv"]["employment"]) == 1
    assert any("transcript.docx: extraction failed" in m for m in msgs(p["flags"], "error"))


def test_scanned_file_goes_as_bytes_text_file_as_text(fx, tmpdb, monkeypatch):
    cid = case_with_files(fx, transcript="transcript.docx")
    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    w.write(db.case_dir(cid) / "scan.pdf")
    db.add_file(cid, "transcript", "scan.pdf", (db.case_dir(cid) / "scan.pdf").read_bytes(), "application/pdf")
    seen = []

    def spy(step, prompt, **kw):
        seen.append((kw["files"], prompt))
        return kw["mock"]

    monkeypatch.setattr(llm, "call", spy)
    extract.build_profile(cid)
    (docx_files, docx_prompt), (pdf_files, pdf_prompt) = sorted(seen, key=lambda x: len(x[0]))  # calls run side by side
    assert docx_files == [] and "Heat Transfer" in docx_prompt
    assert len(pdf_files) == 1 and pdf_files[0][1] == "application/pdf" and "Heat Transfer" not in pdf_prompt


# ---- demo case ----------------------------------------------------------------
def test_create_demo_case_fills_the_four_slots(tmpdb):
    cid = extract.create_demo_case()
    assert db.get_case(cid)["code"].startswith("DEMO-")
    assert {s: len(db.list_files(cid, s)) for s in db.SLOTS} == {"transcript": 1, "resume": 1, "letter": 1, "project": 1, "draft": 0}
