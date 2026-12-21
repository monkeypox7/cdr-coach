"""The sign-in page: shown first, wrong passwords refused, the right one opens the app, Sign out closes it again.
Made-up names and passwords, a throw-away database, offline mock mode."""
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

UI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(UI))
import data  # noqa: E402
from core import auth, db  # noqa: E402


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    monkeypatch.setenv("CE_LOGIN", "on")
    monkeypatch.delenv("CE_DATA", raising=False)
    monkeypatch.setattr(data, "JOBS", {})
    monkeypatch.setattr(data, "_OVERVIEW", {})
    db.init_db()
    auth.add_user("testuser", "correct horse")


def open_app():
    return AppTest.from_file(str(UI / "app.py"), default_timeout=60).run()


def sign_in(at, name, password):
    at.text_input(key="login_name").set_value(name)
    at.text_input(key="login_password").set_value(password)
    at.button[0].click()
    return at.run()


def form_shown(at):
    return any(t.key == "login_name" for t in at.text_input)


def texts(at):
    return " ".join(m.value for m in at.markdown)


def test_nobody_signed_in_sees_only_the_form(env):
    at = open_app()
    assert not at.exception
    assert form_shown(at) and at.text_input(key="login_password")
    assert "Sign in" in texts(at)
    assert "New report" not in str(at.sidebar) and "Client reports" not in texts(at)  # nothing of the app is built


def test_a_wrong_password_shows_one_plain_message_and_stays_on_the_form(env):
    at = sign_in(open_app(), "testuser", "not the password")
    assert "Wrong name or password." in texts(at)
    assert form_shown(at)
    assert "auth_token" not in at.session_state


def test_the_right_password_opens_the_app_and_shows_who_is_in(env):
    at = sign_in(open_app(), "TESTUSER", "correct horse")  # any letter case; the saved spelling is shown
    assert not at.exception
    assert not form_shown(at)
    assert "Signed in as <b>testuser</b>" in texts(at)
    assert at.session_state["auth_token"] and at.session_state["cookie_token"] == at.session_state["auth_token"]


def test_a_token_from_an_earlier_visit_signs_the_person_in_without_the_form(env, monkeypatch):
    token = auth.start_session("testuser")
    monkeypatch.setattr("login._stored_token", lambda: token)
    at = open_app()
    assert not form_shown(at) and "Signed in as <b>testuser</b>" in texts(at)


def test_a_stale_or_removed_persons_token_shows_the_form(env, monkeypatch):
    token = auth.start_session("testuser")
    auth.remove_user("testuser")
    monkeypatch.setattr("login._stored_token", lambda: token)
    assert form_shown(open_app())


def test_sign_out_ends_the_session_and_shows_the_form(env):
    at = sign_in(open_app(), "testuser", "correct horse")
    token = at.session_state["auth_token"]
    at.button(key="sign_out").click()
    at = at.run()
    assert form_shown(at)
    assert auth.session_user(token) is None


def test_five_wrong_tries_lock_the_name_and_the_message_says_so(env):
    at = open_app()
    for _ in range(auth.LOCK_AFTER):
        at = sign_in(at, "testuser", "nope nope nope")
    at = sign_in(at, "testuser", "correct horse")
    assert "Too many wrong tries" in texts(at) and form_shown(at)


def test_with_no_accounts_the_form_says_how_to_make_the_first_one(env):
    auth.remove_user("testuser")
    assert "users.bat add NAME" in texts(open_app())


def test_with_sign_in_off_the_app_opens_straight_away(env, monkeypatch):
    monkeypatch.setenv("CE_LOGIN", "off")
    at = open_app()
    assert not at.exception and not form_shown(at) and "Signed in as" not in texts(at)
