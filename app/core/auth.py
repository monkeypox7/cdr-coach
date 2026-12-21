"""Sign-in for the live app: who may use it. Standard library only.
A password is stored as a scrypt hash, never as text. A session is a random token: the browser keeps the token and the
database keeps only its hash, so a copy of the database cannot be used to sign in. Five wrong tries in a row lock a
name for 15 minutes. CE_LOGIN=off in .env turns the sign-in page off (a local PC only, never on a server)."""
import hashlib
import hmac
import os
import re
import secrets
import time

from dotenv import load_dotenv

from . import db

load_dotenv(db.ROOT / ".env")

LOCK_AFTER, LOCK_SECONDS = 5, 15 * 60
SESSION_DAYS = 14
MIN_PASSWORD = 8
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{2,39}")
_WRONG = "Wrong name or password."


class SignInError(ValueError):
    """A plain message the person can read."""


def enabled():
    return os.getenv("CE_LOGIN", "on").strip().lower() not in ("off", "0", "false", "no")


# ---------- passwords ----------

def _hash(password, salt=None, n=2 ** 14, r=8, p=1):
    salt = salt or os.urandom(16)
    h = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=32)
    return f"scrypt${n}${r}${p}${salt.hex()}${h.hex()}"


def _verify(password, stored):
    try:
        _, n, r, p, salt, h = stored.split("$")
        new = hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(new.hex(), h)
    except (ValueError, TypeError):
        return False


_DUMMY = _hash("no such user")  # a name that does not exist costs the same time as one that does


def _check_new(name, password):
    name = (name or "").strip()
    if not _NAME.fullmatch(name):
        raise ValueError("A name is 3 to 40 letters, numbers, dots, dashes or underscores, for example sabin.")
    if len(password or "") < MIN_PASSWORD:
        raise ValueError(f"A password needs at least {MIN_PASSWORD} characters.")
    return name


# ---------- people ----------

def add_user(name, password):
    name = _check_new(name, password)
    db.init_db()
    with db.conn() as c:
        if c.execute("SELECT 1 FROM users WHERE name=?", (name,)).fetchone():
            raise ValueError(f"'{name}' already exists. Use passwd to change the password.")
        c.execute("INSERT INTO users(name, pw_hash, created_at) VALUES(?,?,?)", (name, _hash(password), db.now()))
    return name


def set_password(name, password):
    _check_new(name, password)
    with db.conn() as c:
        done = c.execute("UPDATE users SET pw_hash=? WHERE name=?", (_hash(password), name.strip())).rowcount
        if not done:
            raise ValueError(f"No user '{name}'.")
        c.execute("DELETE FROM sessions WHERE user=? COLLATE NOCASE", (name.strip(),))  # signed out everywhere


def remove_user(name):
    with db.conn() as c:
        done = c.execute("DELETE FROM users WHERE name=?", (name.strip(),)).rowcount
        c.execute("DELETE FROM sessions WHERE user=? COLLATE NOCASE", (name.strip(),))
    if not done:
        raise ValueError(f"No user '{name}'.")


def list_users():
    db.init_db()
    return db._rows("SELECT name, created_at FROM users ORDER BY name")


# ---------- signing in ----------

def sign_in(name, password):
    """-> the saved spelling of the name. SignInError with a plain message when it is wrong or the name is locked."""
    name, now, error, saved = (name or "").strip(), int(time.time()), "", ""
    with db.conn() as c:  # the message is raised after this block: an exception inside would undo the failure record
        c.execute("DELETE FROM login_fails WHERE at < ?", (now - LOCK_SECONDS,))
        fails = [r[0] for r in c.execute("SELECT at FROM login_fails WHERE user=? COLLATE NOCASE ORDER BY at", (name,))]
        if len(fails) >= LOCK_AFTER:
            wait = max(1, -(-(fails[-LOCK_AFTER] + LOCK_SECONDS - now) // 60))
            error = f"Too many wrong tries. Wait {wait} minute{'s' if wait != 1 else ''} and try again."
        else:
            row = c.execute("SELECT name, pw_hash FROM users WHERE name=?", (name,)).fetchone()
            if _verify(password or "", row["pw_hash"] if row else _DUMMY) and row is not None:
                c.execute("DELETE FROM login_fails WHERE user=? COLLATE NOCASE", (name,))
                saved = row["name"]
            else:
                c.execute("INSERT INTO login_fails(user, at) VALUES(?,?)", (name.lower(), now))
                error = _WRONG
    if error:
        raise SignInError(error)
    return saved


def start_session(name):
    """-> a new random token to keep in the browser. Only its hash is saved."""
    token, now = secrets.token_urlsafe(32), int(time.time())
    with db.conn() as c:
        c.execute("DELETE FROM sessions WHERE expires_at < ?", (now,))
        c.execute("INSERT INTO sessions(token_hash, user, expires_at) VALUES(?,?,?)",
                  (hashlib.sha256(token.encode()).hexdigest(), name, now + SESSION_DAYS * 86400))
    return token


def session_user(token):
    """The name this token belongs to, or None (unknown, expired, or the person was removed)."""
    if not token:
        return None
    with db.conn() as c:
        row = c.execute("SELECT s.user FROM sessions s JOIN users u ON u.name = s.user COLLATE NOCASE "
                        "WHERE s.token_hash=? AND s.expires_at > ?",
                        (hashlib.sha256(str(token).encode()).hexdigest(), int(time.time()))).fetchone()
    return row["user"] if row else None


def end_session(token):
    if token:
        with db.conn() as c:
            c.execute("DELETE FROM sessions WHERE token_hash=?", (hashlib.sha256(str(token).encode()).hexdigest(),))
