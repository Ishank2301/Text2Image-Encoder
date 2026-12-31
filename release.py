"""Prepare a fresh Vercel upload folder outside the source tree."""
from pathlib import Path
import shutil
import sys
from build_registry import build
from tempfile import TemporaryDirectory
from contextlib import closing
import sqlite3
import os

src = Path(__file__).resolve().parent
dest = Path(sys.argv[1]).resolve()
if dest.is_relative_to(src):
    raise ValueError("Use a separate deployment directory.")
dest.mkdir(parents=True,exist_ok=True)
files = ["web/index.html", "web/codec.js", "api/health.py", "api/encode.py",
         "api/decode.py", "api/import.py", "service.py", "codec.py", "vercel.json"]
for entry in dest.iterdir():
    if entry.name not in (".vercel", ".gitignore", "registry.sqlite", "requirements.txt", "web", "api", "codec.py", "service.py", "vercel.json"):
        raise ValueError("Use a fresh release directory.")
def contents(path):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise ValueError("Damaged registry")
        return (db.execute("SELECT * FROM scales ORDER BY size").fetchall(),
                db.execute("SELECT * FROM octets ORDER BY value").fetchall())


with TemporaryDirectory(dir=dest) as tmp:
    staged = Path(tmp)
    build(staged / "registry.sqlite")
    registry = dest / "registry.sqlite"
    if registry.exists() and contents(registry) != contents(staged / "registry.sqlite"):
        raise ValueError("Stale registry. Build in a fresh directory.")
    for path in files:
        (staged / path).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src / path, staged / path)
    shutil.copyfile(src / "requirements-api.txt", staged / "requirements.txt")
    for path in files + ["requirements.txt", "registry.sqlite"]:
        (dest / path).parent.mkdir(exist_ok=True, parents=True)
        os.replace(staged / path, dest / path)
