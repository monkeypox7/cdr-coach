"""db.conn: the folder and WAL are set up once per database file, and a new file still gets both."""
from core import db


def test_each_new_database_file_gets_its_folder_and_wal(tmp_path, monkeypatch):
    for name in ("one", "two"):
        folder = tmp_path / name
        monkeypatch.setattr(db, "DATA", folder)
        monkeypatch.setattr(db, "DB_PATH", folder / "app.db")
        for _ in range(2):  # the second connection skips the set-up and must still work
            with db.conn() as c:
                mode = c.execute("PRAGMA journal_mode").fetchone()[0]
        assert folder.is_dir() and mode == "wal"
