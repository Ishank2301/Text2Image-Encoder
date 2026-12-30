"""Prepare a fresh Vercel upload folder outside the source tree."""
from pathlib import Path
import shutil
import sys
from build_registry import build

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
for path in files:
    (dest/path).parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(src/path,dest/path)
shutil.copyfile(src/"requirements-api.txt",dest/"requirements.txt")
if not (dest/"registry.sqlite").exists():
    build(dest/"registry.sqlite")
