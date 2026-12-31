"""Same-origin PNG codec API. Request and response payloads are never persisted."""
from contextlib import closing
from http.server import BaseHTTPRequestHandler
from io import BytesIO
from pathlib import Path
import json
import re
import sqlite3
from zipfile import BadZipFile, ZipFile

from defusedxml.ElementTree import fromstring
from defusedxml.common import DefusedXmlException
from xml.etree.ElementTree import ParseError
from PIL import Image, ImageColor
from codec import binary_to_image, decode_image, text_to_binary

REGISTRY = Path(__file__).with_name("registry.sqlite").as_uri() + "?mode=ro&immutable=1"
MAX_UPLOAD = 3 * 1024 * 1024
MAX_TEXT = 128 * 1024


def registry(size=None):
    with closing(sqlite3.connect(REGISTRY, uri=True)) as db:
        db.execute("PRAGMA query_only = ON")
        limits = dict(db.execute("SELECT size,capacity FROM scales ORDER BY size"))
        lookup = dict(db.execute("SELECT value,bits FROM octets ORDER BY value"))
    if (limits != {scale: min(1024, 4096 // scale)**2 // 8 for scale in range(1, 11)}
            or lookup != {n: format(n, "08b") for n in range(256)}):
        raise sqlite3.DatabaseError("Unexpected registry")
    if size is not None and size not in limits:
        raise ValueError("Use a supported scale.")
    return limits, lookup


def document(data):
    with ZipFile(BytesIO(data)) as doc:
        item = doc.getinfo("word/document.xml")
        if item.file_size > 2 * 1024 * 1024 or item.flag_bits & 1:
            raise ValueError("DOCX content is too large or encrypted.")
        xml = doc.read(item)
    root = fromstring(xml, forbid_dtd=True)
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    return "\n".join("".join(text.text or "" for text in p.iter(ns+"t")) for p in root.iter(ns+"p"))


def convert(action, data, size, one, zero):
    limits, lookup = registry(size)
    if action == "import":
        text = document(data) if data.startswith(b"PK\x03\x04") else data.decode("utf-8-sig")
        if not text or "\0" in text or len(text.encode()) > MAX_TEXT:
            raise ValueError("Use up to 128 KiB of nonempty UTF-8 text without NUL.")
        return {"text": text}
    if not all(re.fullmatch(r"#[0-9a-fA-F]{6}", color) for color in (one, zero)):
        raise ValueError("Choose valid colors.")
    palette = ImageColor.getrgb(one), ImageColor.getrgb(zero)
    if palette[0] == palette[1]:
        raise ValueError("Use two different colors.")
    if action == "encode":
        if not data or len(data) > limits[size] or b"\0" in data:
            raise ValueError("Use a shorter nonempty text without NUL or reduce the scale.")
        bits = text_to_binary(data.decode("utf-8"), lookup)
        image = binary_to_image(bits, size, *palette)
        output = BytesIO()
        image.save(output, format="PNG")
        return output.getvalue()
    if action == "decode":
        if not data.endswith(b"\x00\x00\x00\x00IEND\xaeB`\x82"):
            raise ValueError("Incomplete PNG")
        with Image.open(BytesIO(data), formats=["PNG"]) as image:
            if image.width > 4096 or image.width != image.height or getattr(image, "is_animated", False):
                raise ValueError("Use the original square PNG.")
            return {"text": decode_image(image, size, *palette, lookup=lookup)}
    raise ValueError("Unsupported operation.")


class CodecHandler(BaseHTTPRequestHandler):
    operation = None

    def log_message(self, *args):
        pass

    def send_payload(self, code, body):
        png = isinstance(body, bytes)
        if not png:
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "image/png" if png else "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "private, no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.operation != "health":
            return self.send_payload(405, {"error": "Use POST."})
        try:
            scales, lookup = registry()
            return self.send_payload(200, {"status": "ok", "database": "sqlite", "octets": len(lookup), "scales": scales})
        except sqlite3.Error:
            return self.send_payload(503, {"error": "Codec registry unavailable."})

    def do_POST(self):
        if self.operation not in ("encode", "decode", "import"):
            return self.send_payload(405, {"error": "Use GET."})
        if self.headers.get("X-Doc2Pixel") != "1" or self.headers.get("Sec-Fetch-Site") == "cross-site":
            return self.send_payload(403, {"error": "Use the application to submit a request."})
        try:
            size = int(self.headers.get("X-Scale", "2"))
            length = int(self.headers.get("Content-Length", "0"))
            maximum = MAX_TEXT if self.operation == "encode" else MAX_UPLOAD
            if length <= 0 or length > maximum:
                return self.send_payload(413, {"error": "Empty or oversized input."})
            data = self.rfile.read(length)
            result = convert(self.operation, data, size,
                             self.headers.get("X-One", ""), self.headers.get("X-Zero", ""))
        except sqlite3.Error:
            return self.send_payload(503, {"error": "Codec registry unavailable."})
        except (OSError, ValueError, KeyError, BadZipFile, DefusedXmlException, ParseError,
                Image.DecompressionBombError, NotImplementedError, SyntaxError, OverflowError):
            return self.send_payload(422, {"error": "Check the file, UTF-8 encoding, original colors, length and scale."})
        return self.send_payload(200, result)
