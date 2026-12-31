"""The human's side: a tiny local web page. This is the only place the human's cards are sent to."""
from __future__ import annotations

import hmac
import json
import secrets
import socketserver
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files

from .game import HUMAN, IllegalMove
from .table import Table

MAX_BODY = 4096
HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'; style-src 'self' 'unsafe-inline'; script-src 'self'; "
    "connect-src 'self'; img-src data:; font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
}

PAGES = {
    "/": ("table.html", "text/html; charset=utf-8"),
    "/table.css": ("table.css", "text/css; charset=utf-8"),
    "/character.css": ("character.css", "text/css; charset=utf-8"),
    "/table.js": ("table.js", "text/javascript; charset=utf-8"),
    "/learn.css": ("learn.css", "text/css; charset=utf-8"),
    "/learn.js": ("learn.js", "text/javascript; charset=utf-8"),
    "/character.js": ("character.js", "text/javascript; charset=utf-8"),
    "/sound.js": ("sound.js", "text/javascript; charset=utf-8"),
    "/baloo2.woff2": ("baloo2.woff2", "font/woff2"),
}


class LocalServer(ThreadingHTTPServer):
    """Without the reverse DNS lookup of the standard server, which can hang for many seconds on a Mac."""

    daemon_threads = True

    def server_bind(self) -> None:
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


class TableServer:
    """Listens on 127.0.0.1 only. A one-time link is exchanged for a cookie, so an old link is worthless."""

    def __init__(self, table: Table) -> None:
        self.table = table
        self._cookie = secrets.token_urlsafe(32)
        self._links: set[str] = set()
        self._lock = threading.Lock()
        self._http = LocalServer(("127.0.0.1", 0), self._handler())
        self.port = self._http.server_address[1]
        threading.Thread(target=self._http.serve_forever, daemon=True).start()

    def one_time_link(self) -> str:
        code = secrets.token_urlsafe(24)
        with self._lock:
            self._links = {code}
        return f"http://127.0.0.1:{self.port}/sit/{code}"

    def close(self) -> None:
        self._http.shutdown()
        self._http.server_close()

    def _use_link(self, code: str) -> bool:
        with self._lock:
            if code in self._links:
                self._links.clear()
                return True
            return False

    def _handler(outer):  # noqa: N805
        name = "no_peek_seat"

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args) -> None:  # stdout belongs to MCP
                pass

            def _send(self, status: int, body: bytes = b"", kind: str = "text/plain; charset=utf-8", **extra) -> None:
                self.send_response(status)
                for key, value in {**HEADERS, "Content-Type": kind, "Content-Length": str(len(body)), **extra}.items():
                    self.send_header(key.replace("_", "-"), value)
                self.end_headers()
                self.wfile.write(body)

            def _json(self, data: dict, status: int = 200) -> None:
                self._send(status, json.dumps(data).encode(), "application/json")

            def _seated(self) -> bool:
                if self.headers.get("Host") != f"127.0.0.1:{outer.port}":  # DNS rebinding
                    return False
                for part in self.headers.get("Cookie", "").split(";"):
                    key, _, value = part.strip().partition("=")
                    if key == f"{name}_{outer.port}" and hmac.compare_digest(value.encode(), outer._cookie.encode()):
                        return True
                return False

            def do_GET(self) -> None:
                if self.path.startswith("/sit/"):
                    if self.headers.get("Host") == f"127.0.0.1:{outer.port}" and (
                        self._seated() or outer._use_link(self.path[5:])
                    ):
                        cookie = f"{name}_{outer.port}={outer._cookie}; HttpOnly; SameSite=Strict; Path=/"
                        # A page, not a redirect: Strict cookies are not sent on a redirect that began elsewhere.
                        page = b"<!doctype html><meta http-equiv=refresh content='0;url=/'>"
                        return self._send(200, page, "text/html; charset=utf-8", Set_Cookie=cookie)
                    return self._send(403, b"This link was already used. Ask your AI to call open_table again.")
                if not self._seated():
                    return self._send(403, b"This seat is taken. Ask your AI to call open_table again.")
                if self.path in PAGES:
                    page, kind = PAGES[self.path]
                    return self._send(200, files(__package__).joinpath("ui", page).read_bytes(), kind)
                if self.path == "/api/table":
                    return self._json(outer.table.human_view())
                if self.path == "/api/notebook":
                    return self._json(outer.table.notebook())
                if self.path == "/api/books":
                    try:
                        return self._json(outer.table.books())
                    except IllegalMove as error:
                        return self._json({"error": str(error)}, 409)
                if self.path == "/hands.txt":
                    download = {"Content_Disposition": 'attachment; filename="no-peek-hands.txt"'}
                    return self._send(200, outer.table.export().encode(), **download)
                return self._send(404)

            def do_POST(self) -> None:
                # The custom header cannot be sent cross-site without CORS, which we never allow.
                if not self._seated() or self.headers.get("X-No-Peek") != "1":
                    return self._send(403)
                try:
                    size = int(self.headers.get("Content-Length", 0))
                    if not 0 <= size <= MAX_BODY:
                        return self._send(413)
                    body = json.loads(self.rfile.read(size) or b"{}")
                    if self.path == "/api/act":
                        outer.table.act(HUMAN, str(body["action"]), int(body.get("amount") or 0))
                    elif self.path == "/api/deal":
                        outer.table.deal()
                    elif self.path == "/api/show":
                        outer.table.show(HUMAN)
                    elif self.path == "/api/ready":
                        outer.table.human_ready()
                    elif self.path == "/api/rematch":
                        outer.table.rematch()
                    elif self.path == "/api/books":
                        outer.table.open_books()
                    elif self.path == "/api/teach":
                        outer.table.teach(int(body["lesson"]), by_human=True)
                    elif self.path == "/api/lesson":
                        outer.table.lesson_step(str(body["do"]), int(body.get("at") or 0), int(body.get("pick") or 0))
                    elif self.path == "/api/say":
                        outer.table.say(HUMAN, body.get("text", ""), str(body.get("emote", "")))
                    else:
                        return self._send(404)
                except IllegalMove as error:
                    return self._json({"error": str(error)}, 409)
                except (ValueError, KeyError, TypeError, AttributeError):
                    return self._json({"error": "Bad request."}, 400)
                self._json(outer.table.human_view())

        return Handler
