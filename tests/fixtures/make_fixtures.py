"""Generate the SYNTHETIC fake client files used by tests and the demo case. All people and firms are invented.

Run: .venv/Scripts/python.exe tests/fixtures/make_fixtures.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app"))
from docx import Document  # noqa: E402

from core.extract import DEMO_CV, DEMO_EDU, DEMO_LETTER, DEMO_NAME  # noqa: E402

HERE = Path(__file__).resolve().parent
JOB = DEMO_CV["employment"][0]


def _month(ym):
    if ym == "present":
        return "Present"
    y, m = map(int, ym.split("-")[:2])
    return date(y, m, 1).strftime("%B %Y")


def transcript_docx(path):
    e = DEMO_EDU
    d = Document()
    d.sections[0].header.paragraphs[0].text = e["university"]
    d.add_heading("Academic Transcript", 1)
    for line in (f"Student: {DEMO_NAME}", f"Faculty: {e['faculty']}", f"Program: {e['program']}",
                 f"Duration: {e['start_year']} - {e['end_year']} ({e['total_semesters']} semesters)",
                 f"Total credit hours: {e['credit_hours']}"):
        d.add_paragraph(line)
    for sem in range(1, e["total_semesters"] + 1):
        d.add_heading(f"Semester {sem}", 3)
        t = d.add_table(rows=1, cols=3)
        t.style = "Table Grid"
        t.rows[0].cells[0].text, t.rows[0].cells[1].text, t.rows[0].cells[2].text = "Subject", "Credit", "Grade"
        for s in (s for s in e["subjects"] if s["semester"] == sem):
            c = t.add_row().cells
            c[0].text, c[1].text, c[2].text = s["name"], s["credit"], s["grade"]
    d.save(path)


def cv_docx(path):
    d = Document()
    d.add_heading(DEMO_CV["name"], 0)
    d.add_heading("Education", 2)
    for c in DEMO_CV["education_claimed"]:
        d.add_paragraph(c)
    d.add_heading("Experience", 2)
    d.add_paragraph(f"{JOB['title']}, {JOB['employer']}, {_month(JOB['start'])} - {_month(JOB['end'])}")
    for duty in JOB["duties"]:
        d.add_paragraph(duty, style="List Bullet")
    d.add_heading("Projects", 2)
    for p in DEMO_CV["projects_mentioned"]:
        d.add_paragraph(f"{p['title']}. {p['description']}")
    d.add_heading("Software", 2)
    d.add_paragraph(", ".join(DEMO_CV["software"]))
    d.add_heading("Skills", 2)
    d.add_paragraph(", ".join(DEMO_CV["skills"]))
    d.save(path)


def letter_docx(path):
    """Reference letter with a letterhead and signature block, but NO pay rate and NO stamp (planted gaps)."""
    L = DEMO_LETTER
    fmt = lambda s: date.fromisoformat(s).strftime("%d %B %Y").lstrip("0")  # noqa: E731
    d = Document()
    head = d.sections[0].header
    head.paragraphs[0].text = L["employer"].upper()
    head.add_paragraph("Plot 12, Industrial Estate, Sampletown")
    d.add_paragraph("Date: 10 March 2023")
    d.add_paragraph("To whom it may concern")
    d.add_heading("Reference letter", 2)
    d.add_paragraph(f"This is to confirm that {DEMO_NAME} worked at {L['employer']} as a full-time {L['job_title']} "
                    f"from {fmt(L['start'])} to {fmt(L['end'])}. The main duties were:")
    for duty in JOB["duties"]:
        d.add_paragraph(duty, style="List Bullet")
    d.add_paragraph(f"{DEMO_NAME} left on good terms and we wish the best for the future.")
    for line in ("Signed: ____________________", "Name: Hari Sample", "Position: Plant Manager",
                 "Email: hari.sample@sample-machine-works.example", "Phone: +00 000 000 000"):
        d.add_paragraph(line)
    d.save(path)


def project_notes(path):
    p = DEMO_CV["projects_mentioned"][0]
    Path(path).write_text(
        f"Final-year project notes by {DEMO_NAME} (fake, for tests)\n"
        f"Title: {p['title']}\n"
        "My part: I selected the tube layout, did the heat duty and pressure drop calculations by hand, "
        "and built the model in the simulation tool.\n"
        "Supervisor: Dr. Sample Supervisor. Duration: 8 months in the last year.\n", encoding="ascii")


def make_pdf(path, lines):
    """Smallest valid one-page PDF with a text layer (Helvetica), written by hand."""
    esc = lambda s: s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")  # noqa: E731
    stream = "BT /F1 10 Tf 12 TL 50 800 Td " + " ".join(f"({esc(x)}) Tj T*" for x in lines) + " ET"
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 5 0 R >> >> "
            "/Contents 4 0 R >>",
            f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("ascii")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii")
    out += b"".join(f"{o:010d} 00000 n \n".encode("ascii") for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii")
    Path(path).write_bytes(out)


def transcript_pdf(path):
    e = DEMO_EDU
    lines = [e["university"], "Transcript summary (text layer test file)", f"Student: {DEMO_NAME}",
             f"Program: {e['program']}", f"Duration: {e['start_year']} - {e['end_year']} ({e['total_semesters']} semesters)"]
    lines += [f"Semester {s['semester']} | {s['name']} | {s['credit']} | {s['grade']}" for s in e["subjects"]]
    make_pdf(path, lines)


def make(out=HERE):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    transcript_docx(out / "transcript.docx")
    cv_docx(out / "cv.docx")
    letter_docx(out / "reference_letter.docx")
    project_notes(out / "final_year_project_notes.txt")
    transcript_pdf(out / "transcript.pdf")
    return out


if __name__ == "__main__":
    print("wrote", *sorted(p.name for p in make().iterdir() if p.name != Path(__file__).name))
