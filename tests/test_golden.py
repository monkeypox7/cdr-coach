"""The golden client (tests/golden.py) runs offline: 3 drafts, nothing invented, blanks stay visible."""
import golden
from core import db


def test_golden_client_offline(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    s = golden.run()
    assert s["drafted"] == 3 and s["invented"] == 0 and s["missing"] > 0 and s["words"] > 0
