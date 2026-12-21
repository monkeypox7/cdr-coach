"""Sign-in: scrypt passwords, lock after wrong tries, session tokens. Throw-away database, made-up names only."""
import types

import pytest

from core import auth, db


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    db.init_db()


def clock(monkeypatch, at):
    """Auth reads the time from `at[0]`, so a test can move the clock without waiting."""
    monkeypatch.setattr(auth, "time", types.SimpleNamespace(time=lambda: at[0]))


def test_a_person_signs_in_with_the_right_password_in_any_letter_case(env):
    auth.add_user("Test.User", "correct horse")
    assert auth.sign_in("test.user", "correct horse") == "Test.User"  # the saved spelling comes back


def test_a_wrong_password_and_an_unknown_name_give_the_same_message(env):
    auth.add_user("testuser", "correct horse")
    with pytest.raises(auth.SignInError) as a:
        auth.sign_in("testuser", "wrong password")
    with pytest.raises(auth.SignInError) as b:
        auth.sign_in("nobody", "wrong password")
    assert str(a.value) == str(b.value) == "Wrong name or password."


def test_the_password_is_saved_only_as_a_scrypt_hash(env):
    auth.add_user("testuser", "correct horse")
    stored = db._rows("SELECT pw_hash FROM users")[0]["pw_hash"]
    assert stored.startswith("scrypt$") and "correct horse" not in stored
    auth.add_user("otheruser", "correct horse")  # a new salt each time
    assert len({r["pw_hash"] for r in db._rows("SELECT pw_hash FROM users")}) == 2


def test_names_and_passwords_are_checked_before_saving(env):
    for bad in ("ab", "has space", "x" * 41, "", "-start"):
        with pytest.raises(ValueError):
            auth.add_user(bad, "correct horse")
    with pytest.raises(ValueError, match="at least 8"):
        auth.add_user("testuser", "short")
    auth.add_user("testuser", "correct horse")
    with pytest.raises(ValueError, match="already exists"):
        auth.add_user("TESTUSER", "another one 1")


def test_five_wrong_tries_lock_the_name_for_fifteen_minutes(env, monkeypatch):
    auth.add_user("testuser", "correct horse")
    at = [1_000_000]
    clock(monkeypatch, at)
    for _ in range(auth.LOCK_AFTER):
        with pytest.raises(auth.SignInError, match="Wrong"):
            auth.sign_in("testuser", "nope nope nope")
    with pytest.raises(auth.SignInError, match="Too many wrong tries. Wait 15 minutes"):
        auth.sign_in("testuser", "correct horse")  # even the right password waits
    at[0] += auth.LOCK_SECONDS + 1
    assert auth.sign_in("testuser", "correct horse") == "testuser"


def test_a_good_sign_in_clears_the_wrong_tries(env, monkeypatch):
    auth.add_user("testuser", "correct horse")
    clock(monkeypatch, [1_000_000])
    for _ in range(auth.LOCK_AFTER - 1):
        with pytest.raises(auth.SignInError):
            auth.sign_in("testuser", "nope nope nope")
    auth.sign_in("testuser", "correct horse")
    for _ in range(auth.LOCK_AFTER - 1):  # the count started again
        with pytest.raises(auth.SignInError, match="Wrong"):
            auth.sign_in("testuser", "nope nope nope")


def test_a_session_token_works_until_it_expires_and_only_its_hash_is_saved(env, monkeypatch):
    auth.add_user("testuser", "correct horse")
    at = [1_000_000]
    clock(monkeypatch, at)
    token = auth.start_session("testuser")
    assert auth.session_user(token) == "testuser" and auth.session_user("not a token") is None
    assert token not in str(db._rows("SELECT * FROM sessions"))
    at[0] += auth.SESSION_DAYS * 86400 + 1
    assert auth.session_user(token) is None


def test_signing_out_changing_the_password_or_removing_the_person_ends_the_session(env):
    auth.add_user("testuser", "correct horse")
    t1, t2 = auth.start_session("testuser"), auth.start_session("testuser")
    auth.end_session(t1)
    assert auth.session_user(t1) is None and auth.session_user(t2) == "testuser"
    auth.set_password("testuser", "a new password")
    assert auth.session_user(t2) is None  # signed out everywhere
    assert auth.sign_in("testuser", "a new password") == "testuser"
    t3 = auth.start_session("testuser")
    auth.remove_user("testuser")
    assert auth.session_user(t3) is None and not db._rows("SELECT 1 FROM sessions")
    with pytest.raises(auth.SignInError):
        auth.sign_in("testuser", "a new password")
    with pytest.raises(ValueError, match="No user"):
        auth.remove_user("testuser")


def test_the_sign_in_page_is_on_unless_ce_login_is_off(monkeypatch):
    monkeypatch.delenv("CE_LOGIN", raising=False)
    assert auth.enabled()
    for v in ("off", "OFF", "0", "false", "no"):
        monkeypatch.setenv("CE_LOGIN", v)
        assert not auth.enabled()
    monkeypatch.setenv("CE_LOGIN", "on")
    assert auth.enabled()


def test_the_command_line_tool_adds_lists_and_removes(env, monkeypatch, capsys):
    import manage_users
    monkeypatch.setattr(manage_users, "_password", lambda: "correct horse")
    assert manage_users.main(["add", "testuser"]) == 0
    assert manage_users.main(["list"]) == 0 and "testuser" in capsys.readouterr().out
    assert manage_users.main(["remove", "testuser"]) == 0
    assert manage_users.main(["bogus"]) == 1
