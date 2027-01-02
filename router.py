"""Local HTTP router for the published handlers and approved browser files."""
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from service import CodecHandler


class Local(CodecHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/health":
            self.operation = "health"
            return super().do_GET()
        if path not in ("/", "/codec.js"):
            return self.send_error(404)
        body = Path("web", "index.html" if path == "/" else "codec.js").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8" if path == "/" else "text/javascript")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in ("/api/encode", "/api/decode", "/api/import"):
            return self.send_error(404)
        self.operation = path.rsplit("/", 1)[-1]
        super().do_POST()


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Local).serve_forever()
