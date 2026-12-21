"""bulk.build_html: pure-function checks (no browser). Synthetic bytes only.
Run from the project root: .venv\\Scripts\\python.exe -m pytest ui_next/tests/test_bulk.py -q"""
import base64
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bulk  # noqa: E402

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
FILES = [("CE1.docx", b"one", DOCX), ("CE2.docx", b"two", DOCX), ("CE3.docx", b"three", DOCX)]


def _entries(page):
    return json.loads(re.search(r"var FILES = (\[.*?\]), LABEL", page, re.S).group(1))


def test_three_entries_with_bytes():
    entries = _entries(bulk.build_html(FILES, "Download all"))
    assert [e["n"] for e in entries] == ["CE1.docx", "CE2.docx", "CE3.docx"]
    assert [base64.b64decode(e["d"]) for e in entries] == [b"one", b"two", b"three"]
    assert all(e["m"] == DOCX for e in entries)


def test_names_are_sanitised():
    page = bulk.build_html([("../x/CE 1 (a)<b>.docx", b"1", DOCX), ("", b"2", ""), ("..", b"3", DOCX)], "L")
    names = [e["n"] for e in _entries(page)]
    assert names == ["_x_CE 1 _a__b_.docx", "file", "file"]
    assert _entries(page)[1]["m"] == "application/octet-stream"


def test_empty_list_gives_empty_string():
    assert bulk.build_html([], "Download all") == ""
    assert bulk.build_html(iter([]), "Download all") == ""


def test_log_key_only_when_given():
    assert "LOG_KEY = null" in bulk.build_html(FILES, "L")
    page = bulk.build_html(FILES, "L", log_key="log_dl")
    assert 'LOG_KEY = "log_dl"' in page
    assert "'.st-key-' + LOG_KEY" in page
    assert 'LOG_KEY = "ascript"' in bulk.build_html(FILES, "L", log_key="a'</script>")  # unsafe chars are dropped


def test_label_is_escaped_and_html_is_ascii():
    page = bulk.build_html(FILES, "Save <all> & \u00e9", log_key="k")
    assert page.isascii()
    assert "<all>" not in page and "Save &lt;all&gt; &amp; &#233;" in page
    assert page.count("</script>") == 1
