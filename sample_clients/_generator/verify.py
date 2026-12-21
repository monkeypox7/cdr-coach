"""Check the generated sample clients. Run: .venv/Scripts/python.exe -I sample_clients/_generator/verify.py
Checks per client: every file reads through the app's own reader (extract.file_text), text is ASCII, PDFs have a text
layer on every page and nothing runs off the page, docx pictures carry alt text, each project folder has a report and
3+ figures, the CV names every project report title, and extract.cross_check(expected_profile()) is empty.
No LLM call, no database, nothing outside sample_clients/ is written."""
import importlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT.parent / "app"))
from docx import Document  # noqa: E402
from PIL import Image  # noqa: E402
from pypdf import PdfReader  # noqa: E402

import lib  # noqa: E402
from core import extract  # noqa: E402

problems = []


def bad(msg):
    problems.append(msg)
    print("  FAIL:", msg)


def norm(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s.lower()).split())


def pdf_overflow(path):
    """Text chunks that start left of the margin or end beyond the right margin (points)."""
    out = []

    def visit(text, cm, tm, font_dict, font_size):
        if not text.strip():
            return
        x = tm[4] * cm[0] + cm[4]
        bold = "Bold" in str((font_dict or {}).get("/BaseFont", ""))
        w = lib.text_width(text, font_size or 10, bold)
        if x < 44 or x + w > 553:
            out.append((round(x), round(w), text[:40]))
    for page in PdfReader(str(path)).pages:
        page.extract_text(visitor_text=visit)
    return out


def check_file(f, rel):
    ext = f.suffix.lower()
    if ext in (".png", ".jpg"):
        with Image.open(f) as im:
            if im.width < 400 or im.height < 250:
                bad(f"{rel}: picture too small {im.size}")
        return "picture"
    if ext not in (".pdf", ".docx", ".txt", ".md"):
        bad(f"{rel}: unexpected file type")
        return ""
    if ext == ".md":
        text, info = f.read_text(encoding="ascii"), "md"
    else:
        d = extract.file_text(f)
        text = d["text"]
        info = f"{len(d['pages'])}p"
        if d["scanned"]:
            bad(f"{rel}: no usable text layer on every page")
        if ext == ".pdf":
            over = pdf_overflow(f)
            if over:
                bad(f"{rel}: text outside the page margins, e.g. {over[:3]}")
        if ext == ".docx":
            doc = Document(str(f))
            blips = doc.element.body.xpath(".//a:blip")
            descr = [x for x in doc.element.body.xpath(".//wp:docPr/@descr") if x.strip()]
            if len(descr) != len(blips) and not rel.startswith("letter"):  # letters hold a signature and a stamp picture
                bad(f"{rel}: {len(blips)} pictures but {len(descr)} alt texts")
            info += f", {len(blips)} pictures"
    nonascii = sorted({c for c in text if ord(c) > 127})
    if nonascii:
        bad(f"{rel}: non-ASCII characters {nonascii[:5]}")
    return f"{info}, {len(text.split())} words"


def title_of(f):
    if f.suffix.lower() == ".docx":
        return Document(str(f)).paragraphs[0].text
    return " ".join(PdfReader(str(f)).pages[0].extract_text().split("\n")[:2])


def check_client(key):
    try:
        mod = importlib.import_module(f"client_{key}")
    except ModuleNotFoundError:
        print(f"client_{key}: module not written yet, skipped")
        return
    base = ROOT / mod.FOLDER
    print(f"\n== {mod.CODE} ({mod.FOLDER})")
    if not base.exists():
        bad(f"{mod.CODE}: folder missing, run build.py {key}")
        return
    files = sorted(p for p in base.rglob("*") if p.is_file())
    for f in files:
        rel = str(f.relative_to(base))
        print(f"  {rel[:98]:<98} {check_file(f, rel)}")
    for slot in ("transcript", "resume", "project"):
        if not any(p.is_relative_to(base / slot) for p in files):
            bad(f"{mod.CODE}: slot folder '{slot}' is empty")
    if mod.CODE != "SAMPLE-A" and not any(p.is_relative_to(base / "letter") for p in files):
        bad(f"{mod.CODE}: letter slot is empty")
    for need in ("ABOUT.md", "details_box.txt"):
        if not (base / need).exists():
            bad(f"{mod.CODE}: {need} missing")
    cv_files = [p for p in files if p.is_relative_to(base / "resume")]
    cv_text = norm(extract.file_text(cv_files[0])["text"]) if cv_files else ""
    projects = sorted(p for p in (base / "project").iterdir() if p.is_dir())
    if len(projects) != 3:
        bad(f"{mod.CODE}: {len(projects)} project folders, expected 3")
    for pr in projects:
        pics = list(pr.glob("*.png"))
        reports = sorted((p for p in pr.iterdir() if p.suffix.lower() in (".docx", ".pdf")), key=lambda p: -p.stat().st_size)
        if len(pics) < 3:
            bad(f"{pr.name}: only {len(pics)} standalone figures")
        if not reports:
            bad(f"{pr.name}: no report file")
            continue
        head = norm(title_of(reports[0]) + " " + extract.file_text(reports[0])["pages"][0][:600])
        words = cv_text.split()
        if not any(" ".join(words[i:i + 8]) in head for i in range(len(words) - 7)):
            bad(f"{pr.name}: no 8-word stretch of the CV matches the report title or first lines")
    prof = mod.expected_profile()
    flags = extract.cross_check(prof)
    print(f"  cross_check(expected_profile): {len(flags)} flags")
    for fl in flags:
        bad(f"{mod.CODE} cross_check {fl['level']}: {fl['message']}")
    edu = prof["education"]
    print("  transcripts:", "; ".join(f"{e['university']} {e['total_semesters']} sem, {len(e['subjects'])} subjects" for e in edu))


if __name__ == "__main__":
    for k in (sys.argv[1:] or ["a", "b", "c"]):
        check_client(k)
    print("\nRESULT:", "ALL CHECKS PASSED" if not problems else f"{len(problems)} problem(s)")
    sys.exit(1 if problems else 0)
