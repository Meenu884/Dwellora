"""Central configuration. Secrets come from environment variables or a git-ignored file."""
import os, secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
DB_PATH = Path(os.environ.get("DWELLORA_DB", BASE_DIR / "database" / "dwellora.db"))
HOST = os.environ.get("DWELLORA_HOST", "127.0.0.1")
PORT = int(os.environ.get("DWELLORA_PORT", "8000"))
PRODUCTION = os.environ.get("DWELLORA_ENV", "development") == "production"
COOKIE_SECURE = PRODUCTION            # Secure flag only when served over HTTPS
COOKIE_NAME = "dwellora_session"
SESSION_TTL_SECONDS = 7 * 24 * 3600
MAX_BODY_BYTES = 64 * 1024
PBKDF2_ITERATIONS = 600_000
# Extra origins allowed to call the API (comma separated). Same-origin is always allowed.
ALLOWED_ORIGINS = {o.strip() for o in os.environ.get("DWELLORA_ALLOWED_ORIGINS", "").split(",") if o.strip()}

def _load_secret() -> bytes:
    env = os.environ.get("DWELLORA_SECRET")
    if env:
        return env.encode()
    f = DB_PATH.parent / ".secret"
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        f.write_text(secrets.token_hex(32))
        try: os.chmod(f, 0o600)
        except OSError: pass
    return f.read_text().strip().encode()

SECRET_KEY = _load_secret()

STATIC_TYPES = {
    ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8", ".svg": "image/svg+xml",
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
    ".ico": "image/x-icon", ".json": "application/json", ".txt": "text/plain; charset=utf-8",
}
