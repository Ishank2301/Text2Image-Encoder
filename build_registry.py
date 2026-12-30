"""Build a deterministic, read-only codec registry. No user content is involved."""
import sqlite3
from pathlib import Path


def build(path):
    if path.exists():
        raise FileExistsError(path)
    db = sqlite3.connect(path)
    try:
        with db:
            db.execute("CREATE TABLE scales (size INTEGER PRIMARY KEY CHECK(size BETWEEN 1 AND 10), capacity INTEGER NOT NULL)")
            db.execute("CREATE TABLE octets (value INTEGER PRIMARY KEY CHECK(value BETWEEN 0 AND 255), bits TEXT NOT NULL UNIQUE CHECK(length(bits) = 8))")
            db.executemany("INSERT INTO scales VALUES (?,?)",
                           [(scale, min(1024, 4096 // scale)**2 // 8) for scale in range(1, 11)])
            db.executemany("INSERT INTO octets VALUES (?,?)", [(n, format(n, "08b")) for n in range(256)])
    finally:
        db.close()


if __name__ == "__main__":
    build(Path(__file__).with_name("registry.sqlite"))
