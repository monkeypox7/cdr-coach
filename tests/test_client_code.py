"""A client is saved and found by a code like PS-0011, never by name. Temp DB, fake data only."""
import pytest

from core import db, extract


@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()
    return tmp_path


@pytest.mark.parametrize("typed,code", [("PS-0011", "PS-0011"), ("ps-0011", "PS-0011"), (" ad 556 ", "AD-556"),
                                        ("PS0011", "PS-0011"), ("ad_556", "AD-556")])
def test_codes_are_normalised(typed, code):
    assert db.normalize_code(typed) == code


@pytest.mark.parametrize("bad", ["", "Ram Sharma", "Ram", "0011", "PS-", "PS-12ab", "TOOLONGPREFIX-1", None])
def test_names_and_junk_are_refused(tmp_db, bad):
    with pytest.raises(ValueError, match="client code"):
        db.create_case(bad)
    assert db.list_cases() == []


def test_create_find_and_no_duplicates(tmp_db):
    a = db.create_case("ps 0011")
    b = db.create_case("AD-556")
    assert db.get_case(a)["code"] == "PS-0011" and db.get_case(a)["name"] == "PS-0011"
    assert "ps-0011" in a and "Ram" not in str(db.get_case(a)) and not any("ram" in p for p in [a, b])
    with pytest.raises(ValueError, match="already used"):
        db.create_case("PS-0011")
    assert [c["code"] for c in db.find_cases("ps-0011")] == ["PS-0011"]
    assert [c["code"] for c in db.find_cases("0011")] == ["PS-0011"]
    assert [c["code"] for c in db.find_cases("ad 55")] == ["AD-556"]
    assert {c["code"] for c in db.find_cases("")} == {"PS-0011", "AD-556"}
    assert db.find_cases("zz") == []
    assert db.get_case_by_code("ps0011")["id"] == a
    assert db.get_case_by_code("nonsense name") is None and db.get_case_by_code("XX-1") is None


def test_next_code(tmp_db):
    assert db.next_code("ps") == "PS-0001"
    db.create_case("PS-0011")
    db.create_case("AD-556")
    assert db.next_code("PS") == "PS-0012" and db.next_code("ad") == "AD-0557"
    with pytest.raises(ValueError):
        db.next_code("123")


def test_demo_case_uses_a_code_and_the_name_is_not_stored(tmp_db):
    one, two = extract.create_demo_case(), extract.create_demo_case()
    assert db.get_case(one)["code"] == "DEMO-0001" and db.get_case(two)["code"] == "DEMO-0002"
    from core import pipeline
    pipeline.analyze(one, ask=False)
    profile = db.kv_get(one, "profile")
    assert profile["cv"]["name"] == ""
    assert extract.DEMO_NAME not in str(profile) and extract.DEMO_NAME.lower().replace(" ", "-") not in one
