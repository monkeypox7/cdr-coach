"""Add, list, remove people who may sign in. Run it on the machine that holds data/ (users.bat on Windows):
    python app/manage_users.py add sabin          asks for the password twice, nothing is echoed
    python app/manage_users.py passwd sabin       new password (signs that person out everywhere)
    python app/manage_users.py remove sabin
    python app/manage_users.py list"""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import auth, db  # noqa: E402


def _password():
    first = getpass.getpass("Password: ")
    if first != getpass.getpass("Password again: "):
        raise ValueError("The two passwords are not the same.")
    return first


def main(argv):
    db.init_db()
    cmd, name = (argv + ["", ""])[:2]
    if cmd == "list":
        users = auth.list_users()
        print("\n".join(f"{u['name']}  (added {u['created_at']})" for u in users) or "No users yet. Add one: add NAME")
    elif cmd in ("add", "passwd") and name:
        (auth.add_user if cmd == "add" else auth.set_password)(name, _password())
        print(f"Done: {name}")
    elif cmd == "remove" and name:
        auth.remove_user(name)
        print(f"Removed: {name}")
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)
