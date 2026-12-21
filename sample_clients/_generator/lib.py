"""Shared builders for the SYNTHETIC sample clients. Every person, firm, place and number is invented.

All text is ASCII only (project rule). Builders: PDF (text layer, optional JPEG pictures), DOCX (CV, letter, report),
PNG figures (xy plot, bars, block diagram, colour map) drawn with Pillow. No outside data, no real documents.

Report blocks for report_docx / Pdf.report: a plain str is a paragraph, or one of
  ("h1", text) ("h2", text) ("b", [bullets]) ("n", [numbered items])
  ("t", caption, header_list, rows)      table with a caption above it
  ("fig", png_path, caption, alt_text)   picture with alt text and a caption below it
  ("note", text)                         small italic line
"""
import io
import math
import random
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont


def asc(s):
    """Raise at build time when a string is not ASCII, so a stray dash or degree sign never ships."""
    s.encode("ascii")
    return s


# ---------------------------------------------------------------- fonts
def font(size, bold=False):
    try:
        return ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
    except OSError:
        return ImageFont.load_default(size=size)


_MEASURE = font(100)
_MEASURE_B = font(100, True)


def text_width(s, size, bold=False):
    return (_MEASURE_B if bold else _MEASURE).getlength(s) / 100.0 * size


# ---------------------------------------------------------------- PDF
def _esc(s):
    return asc(s).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class Pdf:
    """Small multi-page A4 PDF writer: text, lines, circles, JPEG pictures. Text layer is real (pypdf reads it)."""
    W, H, LM, RM, TOP, BOT = 595, 842, 50, 545, 800, 60

    def __init__(self, footer=""):
        self.pages, self.images, self.footer = [], [], footer
        self.new_page()

    def new_page(self):
        self.pages.append({"ops": [], "imgs": []})
        self.y = self.TOP

    @property
    def ops(self):
        return self.pages[-1]["ops"]

    def text(self, x, y, s, size=10, bold=False):
        self.ops.append(f"BT /{'F2' if bold else 'F1'} {size} Tf {x:.1f} {y:.1f} Td ({_esc(s)}) Tj ET")

    def line(self, x1, y1, x2, y2, w=0.5):
        self.ops.append(f"{w} w {x1:.1f} {y1:.1f} m {x2:.1f} {y2:.1f} l S")

    def circle(self, cx, cy, r, w=1.0):
        k = 0.5523 * r
        self.ops.append(f"{w} w {cx + r:.1f} {cy:.1f} m "
                        f"{cx + r:.1f} {cy + k:.1f} {cx + k:.1f} {cy + r:.1f} {cx:.1f} {cy + r:.1f} c "
                        f"{cx - k:.1f} {cy + r:.1f} {cx - r:.1f} {cy + k:.1f} {cx - r:.1f} {cy:.1f} c "
                        f"{cx - r:.1f} {cy - k:.1f} {cx - k:.1f} {cy - r:.1f} {cx:.1f} {cy - r:.1f} c "
                        f"{cx + k:.1f} {cy - r:.1f} {cx + r:.1f} {cy - k:.1f} {cx + r:.1f} {cy:.1f} c S")

    def image(self, png_path, x, y, w):
        """Place a picture as JPEG; returns its height. y is the top edge."""
        im = Image.open(png_path).convert("RGB")
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=88)
        h = w * im.height / im.width
        self.images.append((buf.getvalue(), im.width, im.height))
        idx = len(self.images)
        self.pages[-1]["imgs"].append(idx)
        self.ops.append(f"q {w:.1f} 0 0 {h:.1f} {x:.1f} {y - h:.1f} cm /Im{idx} Do Q")
        return h

    def need(self, h):
        if self.y - h < self.BOT:
            self.new_page()

    def wrap(self, s, size, maxw, bold=False):
        out, cur = [], ""
        for word in asc(s).split():
            t = (cur + " " + word).strip()
            if text_width(t, size, bold) <= maxw or not cur:
                cur = t
            else:
                out.append(cur)
                cur = word
        return out + ([cur] if cur else [])

    def para(self, s, size=10, bold=False, x=None, maxw=None, gap=5, lead=1.35):
        x = self.LM if x is None else x
        maxw = (self.RM - x) if maxw is None else maxw
        for ln in self.wrap(s, size, maxw, bold):
            self.need(size * lead)
            self.y -= size * lead
            self.text(x, self.y, ln, size, bold)
        self.y -= gap

    def head(self, s, size=12):
        self.need(size * 3)
        self.y -= 6
        self.para(s, size, True, gap=3)

    def bullets(self, items, size=10):
        for it in items:
            self.need(size * 1.4)
            lines = self.wrap(it, size, self.RM - self.LM - 16)
            for i, ln in enumerate(lines):
                self.y -= size * 1.35
                self.need(0)
                if i == 0:
                    self.text(self.LM + 4, self.y, "-", size)
                self.text(self.LM + 16, self.y, ln, size)
        self.y -= 4

    def table(self, header, rows, widths, size=9):
        """Plain ruled table; header bold. widths in points (sum <= 495)."""
        def row(cells, bold):
            lines = [self.wrap(c, size, w - 6, bold) or [""] for c, w in zip(cells, widths)]
            n = max(len(l) for l in lines)
            self.need(n * size * 1.3 + 6)
            top = self.y
            for ci, (ls, w) in enumerate(zip(lines, widths)):
                x = self.LM + sum(widths[:ci])
                for li, ln in enumerate(ls):
                    self.text(x + 3, top - size * 1.2 - li * size * 1.3, ln, size, bold)
            self.y = top - n * size * 1.3 - 4
            self.line(self.LM, self.y, self.LM + sum(widths), self.y, 0.4)
        self.line(self.LM, self.y, self.LM + sum(widths), self.y, 0.8)
        row(header, True)
        for r in rows:
            row([str(c) for c in r], False)
        self.y -= 6

    def report(self, blocks):
        fig = tab = 0
        for b in blocks:
            if isinstance(b, str):
                self.para(b)
            elif b[0] == "h1":
                self.head(b[1], 13)
            elif b[0] == "h2":
                self.head(b[1], 11)
            elif b[0] == "b":
                self.bullets(b[1])
            elif b[0] == "n":
                self.bullets([f"{i}. {t}" for i, t in enumerate(b[1], 1)])
            elif b[0] == "note":
                self.para(b[1], 8.5)
            elif b[0] == "t":
                tab += 1
                self.para(f"Table {tab}: {b[1]}", 9, True, gap=2)
                n = len(b[2])
                ws = b[4] if len(b) > 4 else [1] * n  # relative weights (cm or points): scaled to the page width
                widths = [w * 495.0 / sum(ws) for w in ws]
                self.table(b[2], b[3], widths)
            elif b[0] == "fig":
                fig += 1
                w = 380
                with Image.open(b[1]) as im:
                    h = w * im.height / im.width
                self.need(h + 30)
                self.image(b[1], self.LM + 40, self.y, w)
                self.y -= h + 12
                self.para(f"Figure {fig}: {b[2]}", 9, False, gap=8)

    def save(self, path):
        for i, pg in enumerate(self.pages, 1):
            if self.footer:
                pg["ops"].append(f"BT /F1 8 Tf {self.LM} 30 Td ({_esc(self.footer)}) Tj ET")
            pg["ops"].append(f"BT /F1 8 Tf {self.RM - 50} 30 Td (Page {i} of {len(self.pages)}) Tj ET")
        objs = [None, None,
                b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
                b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
        img_ids = []
        for data, w, h in self.images:
            head = (f"<< /Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace /DeviceRGB "
                    f"/BitsPerComponent 8 /Filter /DCTDecode /Length {len(data)} >>\nstream\n").encode("ascii")
            objs.append(head + data + b"\nendstream")
            img_ids.append(len(objs))
        kids = []
        for pg in self.pages:
            stream = "\n".join(pg["ops"]).encode("ascii")
            objs.append(f"<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"\nendstream")
            cid = len(objs)
            xo = "".join(f"/Im{i} {img_ids[i - 1]} 0 R " for i in pg["imgs"])
            objs.append((f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.W} {self.H}] /Resources << /Font "
                         f"<< /F1 3 0 R /F2 4 0 R >> /XObject << {xo}>> >> /Contents {cid} 0 R >>").encode("ascii"))
            kids.append(len(objs))
        objs[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
        objs[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>".encode("ascii")
        out, offs = b"%PDF-1.4\n", []
        for i, o in enumerate(objs, 1):
            offs.append(len(out))
            out += f"{i} 0 obj\n".encode("ascii") + o + b"\nendobj\n"
        xref = len(out)
        out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii")
        out += b"".join(f"{o:010d} 00000 n \n".encode("ascii") for o in offs)
        out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(out)


# ---------------------------------------------------------------- transcript (PDF)
POINTS = {"A": 4.0, "A-": 3.7, "B+": 3.3, "B": 3.0, "B-": 2.7, "C+": 2.3, "C": 2.0}


def grades_for(seed, n, weights=(5, 7, 7, 6, 3, 1)):
    r = random.Random(seed)
    return r.choices(["A", "A-", "B+", "B", "B-", "C+"], weights=weights, k=n)


def gpa(rows):
    cr = sum(c for _, c, _ in rows)
    return sum(c * POINTS[g] for _, c, g in rows) / cr, cr


def transcript_pdf(path, t):
    """t: uni, address, office, student, student_id, faculty, program, level, start_year, end_year, semesters
    {n: (period, [(name, credit), ...])}, seed, issue, controller, extra (list of lines), seal_name."""
    pdf = Pdf(footer=f"{t['uni']} - computer generated transcript - SYNTHETIC TEST DOCUMENT")
    cx = (pdf.LM + pdf.RM) / 2

    def centred(s, size, bold=False):
        pdf.y -= size * 1.5
        pdf.text(cx - text_width(s, size, bold) / 2, pdf.y, s, size, bold)

    centred(t["uni"].upper(), 15, True)
    centred(t["address"], 9)
    centred(t["office"], 10, True)
    pdf.y -= 4
    pdf.line(pdf.LM, pdf.y, pdf.RM, pdf.y, 1.2)
    centred("ACADEMIC TRANSCRIPT", 13, True)
    pdf.y -= 8
    n_sem = len(t["semesters"])
    all_rows, graded = [], {}
    seed_i = 0
    for n, (period, courses) in t["semesters"].items():
        gs = grades_for(f"{t['seed']}-{n}", len(courses))
        graded[n] = [(nm, cr, g) for (nm, cr), g in zip(courses, gs)]
        all_rows += graded[n]
    cgpa, total_cr = gpa(all_rows)
    info = [("Student", t["student"]), ("Student ID", t["student_id"]), ("Faculty", t["faculty"]),
            ("Program", t["program"]), ("Level", t["level"]),
            ("Duration", f"{t['start_year']} - {t['end_year']} ({n_sem} semesters)"),
            ("Total credit hours", f"{total_cr}"), ("Cumulative GPA", f"{cgpa:.2f} / 4.00"),
            ("Date of issue", t["issue"])]
    for k, v in info:
        pdf.y -= 13
        pdf.text(pdf.LM, pdf.y, f"{k}:", 10, True)
        pdf.text(pdf.LM + 110, pdf.y, v, 10)
    for ln in t.get("extra", []):
        pdf.y -= 12
        pdf.text(pdf.LM, pdf.y, ln, 8.5)
    pdf.y -= 8
    widths = [60, 265, 55, 55, 60]
    for n, (period, courses) in t["semesters"].items():
        need = 16 + (len(courses) + 2) * 14
        pdf.need(need)
        pdf.y -= 8
        pdf.text(pdf.LM, pdf.y - 10, f"Semester {n}  ({period})", 11, True)
        pdf.y -= 14
        pdf.table(["Code", "Subject", "Credit", "Grade", "Points"],
                  [(f"{t['code']}{n}{i:02d}", nm, str(cr), g, f"{POINTS[g]:.1f}")
                   for i, (nm, cr, g) in enumerate(graded[n], 1)], widths)
        sg, sc = gpa(graded[n])
        pdf.y += 2
        pdf.text(pdf.LM + 3, pdf.y - 9, f"Semester credits: {sc}    Semester GPA: {sg:.2f}", 9, True)
        pdf.y -= 16
    pdf.need(150)
    pdf.y -= 6
    pdf.para("Grading scale: A = 4.0, A- = 3.7, B+ = 3.3, B = 3.0, B- = 2.7, C+ = 2.3, C = 2.0 (pass). "
             f"Total credit hours earned: {total_cr}. Cumulative GPA: {cgpa:.2f} / 4.00.", 8.5)
    pdf.para("This transcript is issued on request of the student. It is not valid without the seal of the "
             "Office of the Controller of Examinations.", 8.5)
    pdf.y -= 30
    sy = pdf.y
    pdf.line(pdf.RM - 180, sy, pdf.RM, sy, 0.8)
    pdf.text(pdf.RM - 180, sy - 12, t["controller"], 9, True)
    pdf.text(pdf.RM - 180, sy - 23, "Controller of Examinations", 9)
    pdf.circle(pdf.LM + 60, sy - 10, 38, 1.2)
    pdf.circle(pdf.LM + 60, sy - 10, 33, 0.5)
    for i, s in enumerate((t["seal_name"], "OFFICIAL SEAL", "EXAMINATIONS")):
        pdf.text(pdf.LM + 60 - text_width(s, 7, True) / 2, sy - 2 - i * 10, s, 7, True)
    pdf.save(path)
    return {"cgpa": round(cgpa, 2), "credits": total_cr, "semesters": n_sem}


# ---------------------------------------------------------------- DOCX helpers
def new_doc(base="Calibri", size=11, margin=2.2):
    d = Document()
    st = d.styles["Normal"]
    st.font.name, st.font.size = base, Pt(size)
    for s in d.sections:
        s.left_margin = s.right_margin = Cm(margin)
        s.top_margin = s.bottom_margin = Cm(2.0)
    return d


def para(d, text, bold=False, italic=False, size=None, align=None, space=6):
    p = d.add_paragraph()
    r = p.add_run(asc(text))
    r.bold, r.italic = bold, italic
    if size:
        r.font.size = Pt(size)
    if align == "c":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(space)
    return p


def shade(cell, color="D9E2F3"):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto")
    sh.set(qn("w:fill"), color)
    tcPr.append(sh)


def table(d, header, rows, widths_cm=None):
    t = d.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    for c, h in zip(t.rows[0].cells, header):
        c.text = asc(str(h))
        c.paragraphs[0].runs[0].bold = True
        shade(c)
    for r in rows:
        cells = t.add_row().cells
        for c, v in zip(cells, r):
            c.text = asc(str(v))
    if widths_cm:
        for row in t.rows:
            for c, w in zip(row.cells, widths_cm):
                c.width = Cm(w)
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(1)
                for r in p.runs:
                    r.font.size = Pt(9.5)
    d.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def picture(d, png, width_cm, alt):
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    shape = p.add_run().add_picture(str(png), width=Cm(width_cm))
    shape._inline.docPr.set("descr", asc(alt))
    shape._inline.docPr.set("name", asc(alt[:40]))
    p.paragraph_format.space_after = Pt(2)


def blocks_to_docx(d, blocks, fig_w=14.0):
    fig = tab = 0
    for b in blocks:
        if isinstance(b, str):
            para(d, b)
        elif b[0] == "h1":
            d.add_heading(asc(b[1]), 1)
        elif b[0] == "h2":
            d.add_heading(asc(b[1]), 2)
        elif b[0] == "b":
            for it in b[1]:
                d.add_paragraph(asc(it), style="List Bullet")
        elif b[0] == "n":
            for it in b[1]:
                d.add_paragraph(asc(it), style="List Number")
        elif b[0] == "note":
            para(d, b[1], italic=True, size=9)
        elif b[0] == "t":
            tab += 1
            para(d, f"Table {tab}: {b[1]}", bold=True, size=10, space=2)
            table(d, b[2], b[3], b[4] if len(b) > 4 else None)
        elif b[0] == "fig":
            fig += 1
            picture(d, b[1], fig_w, b[3])
            para(d, f"Figure {fig}: {b[2]}", italic=True, size=9.5, align="c", space=10)


def report_docx(path, title, meta_lines, blocks, header="", footer=""):
    """meta_lines: list of 'Label: value' strings shown under the title."""
    d = new_doc()
    if header:
        d.sections[0].header.paragraphs[0].text = asc(header)
    if footer:
        d.sections[0].footer.paragraphs[0].text = asc(footer)
    d.add_heading(asc(title), 0)
    for m in meta_lines:
        para(d, m, size=10, space=1)
    d.add_paragraph()
    blocks_to_docx(d, blocks)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    d.save(str(path))


# ---------------------------------------------------------------- CV and letter (DOCX)
def cv_docx(path, c):
    """c: name, contact (list), summary, education [(degree line, details)], employment
    [(title, employer, place, period, [bullets])], projects [(title, text)], software, skills,
    certifications, languages, extra [(heading, [lines])]."""
    d = new_doc("Calibri", 10.5, 2.0)
    d.add_heading(asc(c["name"]), 0)
    para(d, " | ".join(c["contact"]), size=9.5)
    d.add_heading("Profile", 2)
    para(d, c["summary"])
    d.add_heading("Education", 2)
    for line, det in c["education"]:
        para(d, line, bold=True, space=1)
        if det:
            para(d, det, size=10)
    if c.get("employment"):
        d.add_heading("Work experience", 2)
        for title, employer, place, period, bullets in c["employment"]:
            para(d, f"{title}, {employer}, {place}, {period}", bold=True, space=2)
            for b in bullets:
                d.add_paragraph(asc(b), style="List Bullet")
    if c.get("projects"):
        d.add_heading("Projects", 2)
        for title, text in c["projects"]:
            para(d, f"{title}. {text}")
    d.add_heading("Software and tools", 2)
    para(d, ", ".join(c["software"]))
    d.add_heading("Skills", 2)
    para(d, ", ".join(c["skills"]))
    for h, lines in c.get("extra", []):
        d.add_heading(h, 2)
        for ln in lines:
            d.add_paragraph(asc(ln), style="List Bullet")
    d.add_heading("Languages", 2)
    para(d, ", ".join(c["languages"]))
    d.save(str(path))


def stamp_png(path, lines, color=(20, 60, 160), size=360):
    im = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    dr = ImageDraw.Draw(im)
    for r, w in ((size // 2 - 6, 6), (size // 2 - 30, 2)):
        dr.ellipse([size // 2 - r, size // 2 - r, size // 2 + r, size // 2 + r], outline=color + (255,), width=w)
    y = size // 2 - 14 * len(lines) // 2 * 2
    for i, ln in enumerate(lines):
        f = font(26 if i == 0 else 20, True)
        w = f.getlength(ln)
        dr.text((size / 2 - w / 2, y + i * 36), ln, font=f, fill=color + (255,))
    im = im.rotate(8, resample=Image.BICUBIC, expand=False)
    bg = Image.new("RGB", im.size, "white")
    bg.paste(im, mask=im.split()[3])
    bg.save(path)


def signature_png(path, seed):
    r = random.Random(seed)
    im = Image.new("RGB", (420, 130), "white")
    dr = ImageDraw.Draw(im)
    pts, x = [], 15
    while x < 400:
        pts.append((x, 70 + math.sin(x / 9.0 + r.random()) * r.randint(12, 36) - (x / 40)))
        x += 4
    dr.line(pts, fill=(15, 25, 90), width=3)
    dr.line([(30, 105), (390, 95 + r.randint(-6, 6))], fill=(15, 25, 90), width=2)
    im.save(path)


def letter_docx(path, L, workdir):
    """L: employer, address, tagline, date (str), ref, subject, intro, period_line, pay_line, duties, closing, signer,
    position, email, phone, stamp (bool), stamp_lines, seed, extra (list of paragraphs)."""
    wd = Path(workdir)
    wd.mkdir(parents=True, exist_ok=True)
    d = new_doc("Calibri", 11, 2.4)
    h = d.sections[0].header
    h.paragraphs[0].text = asc(L["employer"].upper())
    h.paragraphs[0].runs[0].bold = True
    h.paragraphs[0].runs[0].font.size = Pt(15)
    h.add_paragraph(asc(L["address"]))
    h.add_paragraph(asc(L["tagline"]))
    para(d, f"Ref: {L['ref']}", size=10, space=1)
    para(d, f"Date: {L['date']}", size=10)
    para(d, "To whom it may concern", bold=True)
    para(d, f"Subject: {L['subject']}", bold=True)
    para(d, L["intro"])
    para(d, L["period_line"])
    para(d, L["pay_line"])
    para(d, "The main engineering duties carried out were:", space=2)
    for it in L["duties"]:
        d.add_paragraph(asc(it), style="List Bullet")
    for ex in L.get("extra", []):
        para(d, ex)
    para(d, L["closing"])
    sig = wd / f"sig_{L['seed']}.png"
    signature_png(sig, L["seed"])
    d.add_picture(str(sig), width=Cm(4.2))
    para(d, f"Name: {L['signer']}", space=1)
    para(d, f"Position: {L['position']}", space=1)
    para(d, f"Email: {L['email']}", space=1)
    para(d, f"Phone: {L['phone']}", space=6)
    if L.get("stamp"):
        st = wd / f"stamp_{L['seed']}.png"
        stamp_png(st, L["stamp_lines"])
        d.add_picture(str(st), width=Cm(3.6))
        para(d, "(Company stamp affixed above)", size=8, italic=True)
    d.save(str(path))


def letter_pdf(path, L, workdir):
    """Same dict as letter_docx, written as a one-page PDF with a text layer, a signature picture and a stamp picture."""
    wd = Path(workdir)
    wd.mkdir(parents=True, exist_ok=True)
    pdf = Pdf(footer=f"{L['employer']} - {L['address']}")
    pdf.y -= 14
    pdf.text(pdf.LM, pdf.y, L["employer"].upper(), 15, True)
    pdf.y -= 13
    pdf.text(pdf.LM, pdf.y, L["address"], 9)
    pdf.y -= 12
    pdf.text(pdf.LM, pdf.y, L["tagline"], 9)
    pdf.y -= 8
    pdf.line(pdf.LM, pdf.y, pdf.RM, pdf.y, 1.2)
    pdf.y -= 6
    pdf.para(f"Ref: {L['ref']}", 10, gap=1)
    pdf.para(f"Date: {L['date']}", 10, gap=8)
    pdf.para("To whom it may concern", 10.5, True)
    pdf.para(f"Subject: {L['subject']}", 10.5, True)
    for t in (L["intro"], L["period_line"], L["pay_line"], "The main engineering duties carried out were:"):
        pdf.para(t, 10)
    pdf.bullets(L["duties"], 10)
    for ex in L.get("extra", []):
        pdf.para(ex, 10)
    pdf.para(L["closing"], 10, gap=8)
    sig = wd / f"sig_{L['seed']}.png"
    signature_png(sig, L["seed"])
    top = pdf.y
    h1 = pdf.image(sig, pdf.LM, top, 120)
    if L.get("stamp"):
        st = wd / f"stamp_{L['seed']}.png"
        stamp_png(st, L["stamp_lines"])
        pdf.image(st, pdf.RM - 120, top + 6, 100)
    pdf.y = top - h1 - 4
    for t in (f"Name: {L['signer']}", f"Position: {L['position']}", f"Email: {L['email']}", f"Phone: {L['phone']}"):
        pdf.para(t, 10, gap=1)
    pdf.save(path)


# ---------------------------------------------------------------- figures (PNG)
NAVY, RED, GREEN, ORANGE, GREY, TEAL = (31, 56, 100), (192, 57, 43), (39, 130, 80), (214, 125, 20), (110, 110, 110), \
    (22, 140, 150)


def nice_ticks(lo, hi, n=6):
    span = hi - lo or 1.0
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=raw)
    start = math.ceil(lo / step - 1e-9) * step
    out, v = [], start
    while v <= hi + 1e-9:
        out.append(round(v, 10))
        v += step
    return out


def _fmt(v):
    return f"{v:g}"


def plot_xy(path, title, xlabel, ylabel, series, xlim=None, ylim=None, size=(1000, 640), vlines=(), hlines=()):
    """series: dicts label, x, y, color, dash (bool), points (bool)."""
    W, H = size
    L, R, T, B = 100, 40, 70, 90
    im = Image.new("RGB", size, "white")
    dr = ImageDraw.Draw(im)
    xs = [v for s in series for v in s["x"]]
    ys = [v for s in series for v in s["y"]]
    x0, x1 = xlim or (min(xs), max(xs))
    y0, y1 = ylim or (min(0, min(ys)), max(ys) * 1.08)
    px = lambda v: L + (v - x0) / (x1 - x0) * (W - L - R)  # noqa: E731
    py = lambda v: H - B - (v - y0) / (y1 - y0) * (H - T - B)  # noqa: E731
    f, fb = font(18), font(22, True)
    dr.text((W / 2 - fb.getlength(title) / 2, 22), title, font=fb, fill=(0, 0, 0))
    for v in nice_ticks(x0, x1):
        dr.line([(px(v), T), (px(v), H - B)], fill=(228, 228, 228), width=1)
        dr.text((px(v) - f.getlength(_fmt(v)) / 2, H - B + 10), _fmt(v), font=f, fill=(0, 0, 0))
    for v in nice_ticks(y0, y1):
        dr.line([(L, py(v)), (W - R, py(v))], fill=(228, 228, 228), width=1)
        dr.text((L - 12 - f.getlength(_fmt(v)), py(v) - 10), _fmt(v), font=f, fill=(0, 0, 0))
    dr.rectangle([L, T, W - R, H - B], outline=(0, 0, 0), width=2)
    for v in vlines:
        dr.line([(px(v), T), (px(v), H - B)], fill=(150, 150, 150), width=2)
    for v in hlines:
        dr.line([(L, py(v)), (W - R, py(v))], fill=(150, 150, 150), width=2)
    for s in series:
        pts = [(px(a), py(b)) for a, b in zip(s["x"], s["y"])]
        col = s.get("color", NAVY)
        if s.get("points"):
            for p in pts:
                dr.ellipse([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], fill=col)
        elif s.get("dash"):
            for i in range(0, len(pts) - 1, 2):
                dr.line([pts[i], pts[i + 1]], fill=col, width=3)
        else:
            dr.line(pts, fill=col, width=3)
    dr.text((W / 2 - f.getlength(xlabel) / 2, H - 40), xlabel, font=f, fill=(0, 0, 0))
    lab = Image.new("RGBA", (int(f.getlength(ylabel)) + 10, 28), (255, 255, 255, 0))
    ImageDraw.Draw(lab).text((5, 2), ylabel, font=f, fill=(0, 0, 0, 255))
    lab = lab.rotate(90, expand=True)
    im.paste(lab, (14, int(H / 2 - lab.height / 2)), lab)
    ly = T + 14
    for s in series:
        if not s.get("label"):
            continue
        lx = W - R - 250
        col = s.get("color", NAVY)
        if s.get("points"):
            dr.ellipse([lx + 12, ly + 6, lx + 24, ly + 18], fill=col)
        else:
            dr.line([(lx, ly + 12), (lx + 36, ly + 12)], fill=col, width=4)
        dr.text((lx + 46, ly + 2), s["label"], font=f, fill=(0, 0, 0))
        ly += 28
    im.save(path)


def bars(path, title, ylabel, cats, groups, size=(1000, 620)):
    """groups: [(label, values, color)]."""
    W, H = size
    L, R, T, B = 100, 40, 70, 100
    im = Image.new("RGB", size, "white")
    dr = ImageDraw.Draw(im)
    f, fb = font(18), font(22, True)
    top = max(v for _, vals, _ in groups for v in vals) * 1.15
    py = lambda v: H - B - v / top * (H - T - B)  # noqa: E731
    dr.text((W / 2 - fb.getlength(title) / 2, 22), title, font=fb, fill=(0, 0, 0))
    for v in nice_ticks(0, top):
        dr.line([(L, py(v)), (W - R, py(v))], fill=(228, 228, 228), width=1)
        dr.text((L - 12 - f.getlength(_fmt(v)), py(v) - 10), _fmt(v), font=f, fill=(0, 0, 0))
    dr.rectangle([L, T, W - R, H - B], outline=(0, 0, 0), width=2)
    slot = (W - L - R) / len(cats)
    bw = slot * 0.7 / len(groups)
    for i, c in enumerate(cats):
        x = L + slot * i + slot * 0.15
        for j, (lab, vals, col) in enumerate(groups):
            x0 = x + j * bw
            dr.rectangle([x0, py(vals[i]), x0 + bw - 3, H - B], fill=col)
            t = _fmt(vals[i])
            dr.text((x0 + bw / 2 - f.getlength(t) / 2, py(vals[i]) - 22), t, font=font(15), fill=(0, 0, 0))
        dr.text((L + slot * i + slot / 2 - f.getlength(c) / 2, H - B + 10), c, font=f, fill=(0, 0, 0))
    lab = Image.new("RGBA", (int(f.getlength(ylabel)) + 10, 28), (255, 255, 255, 0))
    ImageDraw.Draw(lab).text((5, 2), ylabel, font=f, fill=(0, 0, 0, 255))
    lab = lab.rotate(90, expand=True)
    im.paste(lab, (14, int(H / 2 - lab.height / 2)), lab)
    lx = W - R - 260
    for k, (lab_, _, col) in enumerate(groups):
        dr.rectangle([lx, T + 14 + k * 28, lx + 22, T + 32 + k * 28], fill=col)
        dr.text((lx + 32, T + 12 + k * 28), lab_, font=f, fill=(0, 0, 0))
    im.save(path)


def blocks(path, title, boxes, arrows, size=(1000, 560), fills=None):
    """boxes: {id: (x, y, w, h, text)} in pixels; arrows: [(id_from, id_to, label)]. Text may hold \\n."""
    im = Image.new("RGB", size, "white")
    dr = ImageDraw.Draw(im)
    f, fb = font(18), font(22, True)
    dr.text((size[0] / 2 - fb.getlength(title) / 2, 14), title, font=fb, fill=(0, 0, 0))
    fills = fills or {}
    for k, (x, y, w, h, t) in boxes.items():
        dr.rectangle([x, y, x + w, y + h], fill=fills.get(k, (232, 240, 252)), outline=NAVY, width=2)
        lines = t.split("\n")
        yy = y + h / 2 - len(lines) * 11
        for ln in lines:
            dr.text((x + w / 2 - f.getlength(ln) / 2, yy), ln, font=f, fill=(0, 0, 0))
            yy += 22

    def edge(b, to):
        x, y, w, h, _ = boxes[b]
        cx, cy = x + w / 2, y + h / 2
        tx, ty, tw, th, _ = boxes[to]
        dx, dy = (tx + tw / 2) - cx, (ty + th / 2) - cy
        if abs(dx) / (w / 2 + tw / 2) > abs(dy) / (h / 2 + th / 2):
            return (x + w if dx > 0 else x, cy)
        return (cx, y + h if dy > 0 else y)
    for a, b, lab in arrows:
        p, q = edge(a, b), edge(b, a)
        dr.line([p, q], fill=(60, 60, 60), width=3)
        ang = math.atan2(q[1] - p[1], q[0] - p[0])
        tip = [q, (q[0] - 14 * math.cos(ang - 0.4), q[1] - 14 * math.sin(ang - 0.4)),
               (q[0] - 14 * math.cos(ang + 0.4), q[1] - 14 * math.sin(ang + 0.4))]
        dr.polygon(tip, fill=(60, 60, 60))
        if lab:
            dr.text(((p[0] + q[0]) / 2 + 6, (p[1] + q[1]) / 2 - 22), lab, font=font(16), fill=RED)
    im.save(path)


def jet(v):
    """0..1 -> RGB like a simulation colour map (blue, cyan, green, yellow, red)."""
    v = min(1.0, max(0.0, v))
    r = min(1, max(0, 1.5 - abs(4 * v - 3)))
    g = min(1, max(0, 1.5 - abs(4 * v - 2)))
    b = min(1, max(0, 1.5 - abs(4 * v - 1)))
    return int(r * 255), int(g * 255), int(b * 255)


def colorbar(dr, x, y, w, h, lo, hi, unit, steps=6):
    f = font(16)
    for i in range(h):
        dr.line([(x, y + i), (x + w, y + i)], fill=jet(1 - i / h))
    dr.rectangle([x, y, x + w, y + h], outline=(0, 0, 0))
    for k in range(steps + 1):
        v = hi - (hi - lo) * k / steps
        dr.text((x + w + 8, y + k * h / steps - 9), f"{v:.4g}", font=f, fill=(0, 0, 0))
    dr.text((x, y - 24), unit, font=f, fill=(0, 0, 0))


def lin(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def fmt_date(iso):
    return date.fromisoformat(iso).strftime("%d %B %Y").lstrip("0")
