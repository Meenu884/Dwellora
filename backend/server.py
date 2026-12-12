"""Dwellora native HTTP server (Python standard library only). Run: python backend/server.py"""
import json, sys, logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config, database, auth, routes
from validation import ValidationError

log = logging.getLogger("dwellora")
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "same-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
                               "connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'",
}

class Handler(BaseHTTPRequestHandler):
    server_version = "Dwellora"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args): log.info("%s - %s", self.address_string(), fmt % args)

    # ---- helpers
    def _send(self, status, body: bytes, ctype, extra=None, head=False):
        self.send_response(status)
        self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        for k, val in SECURITY_HEADERS.items(): self.send_header(k, val)
        if config.PRODUCTION: self.send_header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        origin = self.headers.get("Origin")
        if origin and origin in config.ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin); self.send_header("Access-Control-Allow-Credentials", "true")
            self.send_header("Vary", "Origin")
        for k, val in (extra or []): self.send_header(k, val)
        self.end_headers()
        if not head: self.wfile.write(body)

    def _json(self, status, payload, cookie=None):
        extra = [("Cache-Control", "no-store")]
        if cookie: extra.append(("Set-Cookie", cookie))
        self._send(status, json.dumps(payload).encode(), "application/json; charset=utf-8", extra)

    def _read_body(self):
        length = self.headers.get("Content-Length")
        if length is None: return {}
        try: n = int(length)
        except ValueError: raise routes.ApiError(400, "Invalid Content-Length.")
        if n > config.MAX_BODY_BYTES:
            self.close_connection = True
            raise routes.ApiError(413, "Request body too large.")
        if n == 0: return {}
        try: body = json.loads(self.rfile.read(n).decode("utf-8"))
        except (ValueError, UnicodeDecodeError): raise routes.ApiError(400, "Request body must be valid JSON.")
        if not isinstance(body, dict): raise routes.ApiError(400, "JSON body must be an object.")
        return body

    # ---- API
    def _api(self, method, parsed):
        try:
            body = self._read_body() if method in ("POST", "PUT") else {}
            query = {k: v[0] for k, v in parse_qs(parsed.query).items()}
            with database.db() as conn:
                token = auth.token_from_cookie(self.headers.get("Cookie"))
                user = auth.user_for_token(conn, token)
                ctx = routes.Ctx(conn, method, query, body, self.headers, self.client_address[0], token, user)
                status, payload = routes.dispatch(ctx, parsed.path)
            self._json(status, payload, ctx.set_cookie)
        except routes.ApiError as e:
            self._json(e.status, {"error": e.message, "details": e.details or {}})
        except ValidationError as e:
            self._json(400, {"error": "Please correct the highlighted fields.", "details": e.errors})
        except Exception:
            log.exception("Unhandled error")
            self._json(500, {"error": "Internal server error."})

    # ---- static files
    def _static(self, parsed, head=False):
        rel = unquote(parsed.path)
        if "\x00" in rel: return self._json(400, {"error": "Bad request."})
        rel = rel.lstrip("/") or "index.html"
        if rel.endswith("/"): rel += "index.html"
        root = config.FRONTEND_DIR.resolve()
        try: target = (root / rel).resolve()
        except (OSError, ValueError): return self._json(400, {"error": "Bad request."})
        ctype = config.STATIC_TYPES.get(target.suffix.lower())
        if not target.is_relative_to(root) or not target.is_file() or ctype is None or any(p.startswith(".") for p in target.relative_to(root).parts):
            return self._send(404, b"<h1>404 Not Found</h1>", "text/html; charset=utf-8", head=head)
        data = target.read_bytes()
        cache = "no-cache" if target.suffix in (".html", ".js", ".css") else "public, max-age=86400"
        self._send(200, data, ctype, [("Cache-Control", cache)], head)

    def _route(self, method):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"): return self._api(method, parsed)
        if method in ("GET", "HEAD"): return self._static(parsed, head=(method == "HEAD"))
        self._json(405, {"error": "Method not allowed."})

    def do_GET(self): self._route("GET")
    def do_HEAD(self): self._route("HEAD")
    def do_POST(self): self._route("POST")
    def do_PUT(self): self._route("PUT")
    def do_DELETE(self): self._route("DELETE")
    def do_OPTIONS(self):
        origin = self.headers.get("Origin")
        extra = []
        if origin and origin in config.ALLOWED_ORIGINS:
            extra = [("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS"),
                     ("Access-Control-Allow-Headers", "Content-Type, X-CSRF-Token")]
        self._send(204, b"", "text/plain", extra)

def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    database.init_db()
    srv = ThreadingHTTPServer((config.HOST, config.PORT), Handler)
    print(f"Dwellora running at http://{config.HOST}:{config.PORT}  (Ctrl+C to stop)")
    try: srv.serve_forever()
    except KeyboardInterrupt: print("\nStopping...")
    finally: srv.server_close()

if __name__ == "__main__":
    main()
