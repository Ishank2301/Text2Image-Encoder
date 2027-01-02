import unittest
from io import BytesIO
from zipfile import ZipFile
from service import registry, convert


class Service(unittest.TestCase):
    def test_registry_and_roundtrip(self):
        capacities, words = registry()
        self.assertEqual(len(words), 256)
        self.assertEqual(capacities[1], 131072)
        for scale in capacities:
            message = "Ishank • नमस्ते 🌎"
            settings = (scale, "#123456", "#654321")
            png = convert("encode", message.encode(), *settings)
            self.assertEqual(convert("decode", png, *settings)["text"], message)
        with self.assertRaises(ValueError):
            convert("encode", b"x" * (capacities[10]+1), *settings)
        with self.assertRaises(ValueError):
            convert("encode", b"a\x00", *settings)

    def test_document(self):
        archive = BytesIO()
        with ZipFile(archive, "w") as doc:
            doc.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:t>Sample</w:t></w:p></w:document>')
        self.assertEqual(convert("import", archive.getvalue(), 2, "", "")["text"], "Sample")


    def test_exact_utf8_capacity(self):
        for scale, capacity in registry()[0].items():
            raw = ("é" * (capacity // 2) + "x" * (capacity % 2)).encode()
            opts = scale, "#102030", "#f0f0f0"
            png = convert("encode", raw, *opts)
            self.assertEqual(convert("decode", png, *opts)["text"].encode(), raw)
            for action, value in [("encode", raw+b"y"), ("decode", png[:-2])]:
                with self.assertRaises(ValueError):
                    convert(action, value, *opts)

    def test_stale_release(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from contextlib import closing
        import sqlite3
        import subprocess
        import sys
        with TemporaryDirectory() as tmp:
            args = [sys.executable, "release.py", tmp]
            subprocess.run(args, check=True)
            target = Path(tmp) / "registry.sqlite"
            with closing(sqlite3.connect(target)) as db, db:
                db.execute("UPDATE scales SET capacity=1 WHERE size=5")
            before = target.read_bytes()
            result = subprocess.run(args, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"Stale registry", result.stderr)
            self.assertEqual(before, target.read_bytes())

    def test_handlers(self):
        from io import BytesIO
        from http.server import HTTPServer
        from http.client import HTTPConnection
        from importlib import import_module
        from threading import Thread
        from unittest.mock import patch
        headers = {"X-Doc2Pixel":"1", "X-One":"#000000", "X-Zero":"#ffffff"}

        def request(action, expected, body=b"text", extra=None):
            handler = import_module("api." + action).handler
            with HTTPServer(("127.0.0.1", 0), handler) as server:
                worker = Thread(target=server.handle_request, daemon=True)
                worker.start()
                conn = HTTPConnection(*server.server_address, timeout=5)
                conn.request("POST", "/", body, {**headers, **(extra or {})})
                response = conn.getresponse()
                self.assertEqual(response.status, expected)
                self.assertIn("no-store", response.getheader("Cache-Control"))
                response.read()
                conn.close()
                worker.join(5)

        request("encode", 403, body=b"", extra={"X-Doc2Pixel":"0"})
        request("encode", 413, body=b"", extra={"Content-Length":"131073"})
        request("encode", 422, extra={"X-Scale":"15"})
        request("encode", 422, extra={"X-Zero":"#000000"})
        request("decode", 422, b"invalid image")
        broken = BytesIO()
        with ZipFile(broken, "w") as z:
            z.writestr("other", "missing main part")
        request("import", 422, broken.getvalue())
        with patch("service.REGISTRY", "file:absent.sqlite?mode=ro"):
            request("encode", 503)
