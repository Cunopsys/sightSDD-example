"""A small favorites list. Each operation opens a fresh SQLite connection."""

import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


@contextmanager
def store(file):
    with closing(sqlite3.connect(file)) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS favorites ("
            "account TEXT, product TEXT, PRIMARY KEY (account, product))"
        )
        yield db


def update(file, account, product, *, favorite):
    with store(file) as db:
        if favorite:
            db.execute("INSERT OR IGNORE INTO favorites VALUES (?, ?)", (account, product))
        else:
            db.execute(
                "DELETE FROM favorites WHERE account = ? AND product = ?", (account, product)
            )


def items(file, account):
    with store(file) as db:
        rows = db.execute(
            "SELECT product FROM favorites WHERE account = ? ORDER BY product", (account,)
        )
        return [row[0] for row in rows]


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        path = Path(folder) / "shop.db"
        update(path, "sam", "blue", favorite=True)
        update(path, "sam", "green", favorite=True)
        print("saved:", items(path, "sam"))
        update(path, "sam", "blue", favorite=False)
        print("removed blue:", items(path, "sam"))
