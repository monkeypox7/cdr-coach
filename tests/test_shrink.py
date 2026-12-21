"""shrink.fit: files are checked and compressed right before a paid call, nothing is limited at upload.
SYNTHETIC pictures only (random noise: it does not compress well, so it stands in for a heavy scan)."""
import io
import os
from types import SimpleNamespace

import pytest
from PIL import Image
from pypdf import PdfReader

from core import db, llm, shrink


def noise(w, h, fmt="PNG"):
    buf = io.BytesIO()
    Image.frombytes("RGB", (w, h), os.urandom(w * h * 3)).save(buf, fmt)
    return buf.getvalue()


def noise_pdf(pages=2, side=1200):
    buf = io.BytesIO()
    first, *rest = [Image.frombytes("RGB", (side, side), os.urandom(side * side * 3)) for _ in range(pages)]
    first.save(buf, "PDF", save_all=True, append_images=rest)
    return buf.getvalue()


def size_of(data):
    return Image.open(io.BytesIO(data)).size


def test_a_small_file_is_sent_exactly_as_it_is():
    png = noise(100, 100)
    assert shrink.fit([(png, "image/png")]) == [(png, "image/png")]
    assert shrink.fit([(b"%PDF-1.4 tiny", "application/pdf")]) == [(b"%PDF-1.4 tiny", "application/pdf")]
    assert shrink.fit([]) == []


def test_a_huge_photo_is_scaled_down_even_when_the_request_would_fit():
    big = noise(2600, 400)  # about 3 MB, wider than 2400 px
    [(out, mime)] = shrink.fit([(big, "image/png")], budget=50 * 1024 * 1024)
    assert mime == "image/jpeg" and len(out) < len(big) and max(size_of(out)) <= 2400


def test_files_over_the_budget_are_compressed_just_enough():
    files = [(noise(1000, 1000), "image/png"), (noise(1000, 1000), "image/png")]
    total = sum(len(d) for d, _ in files)
    out = shrink.fit(files, budget=1_300_000)
    assert sum(len(d) for d, _ in out) <= 1_300_000 < total
    assert all(m == "image/jpeg" and max(size_of(d)) <= 1800 for d, m in out), "a gentle rung was enough, not the harshest"


def test_a_scanned_pdf_keeps_its_pages_when_compressed():
    pdf = noise_pdf(pages=2)
    budget = int(len(pdf) * 0.6)
    [(out, mime)] = shrink.fit([(pdf, "application/pdf")], budget=budget)
    assert mime == "application/pdf" and len(out) <= budget
    pages = PdfReader(io.BytesIO(out)).pages
    assert len(pages) == 2 and all(len(p.images) == 1 for p in pages)


def test_what_cannot_be_made_to_fit_is_refused_before_any_paid_call():
    with pytest.raises(shrink.FileTooBig, match="Too big to send"):
        shrink.fit([(noise(500, 500), "image/png")], budget=1000)


def test_unreadable_or_unknown_files_pass_through_unchanged():
    files = [(b"not an image", "image/png"), (b"not a pdf", "application/pdf"), (b"x" * 50, "text/plain")]
    assert shrink.fit(files, budget=10_000) == files


def test_llm_call_sends_the_compressed_file_and_stops_when_it_cannot_fit(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    db.init_db()
    monkeypatch.delenv("LLM_MOCK", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    sent = []

    def generate_content(model, contents, config):
        sent.append(contents)
        return SimpleNamespace(usage_metadata=None, text="ok")

    monkeypatch.setattr(llm, "_get_client", lambda: SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
    big = noise(2600, 400)
    assert llm.call("extract_cv", "read it", files=[(big, "image/png")]) == "ok"
    part = sent[0][0].inline_data
    assert part.mime_type == "image/jpeg" and len(part.data) < len(big)

    monkeypatch.setenv("GEMINI_MAX_SEND_MB", "0.001")  # about 1 KB: cannot fit
    sent.clear()
    with pytest.raises(shrink.FileTooBig):
        llm.call("extract_cv", "read it", files=[(big, "image/png")])
    assert sent == [], "no request is made for a file that cannot fit"
