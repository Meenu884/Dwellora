"""Password hashing, session tokens and CSRF tokens using only the standard library."""
import hashlib, hmac, secrets
from datetime import datetime, timedelta, timezone
from http.cookies import SimpleCookie
import config

def now(): return datetime.now(timezone.utc)
def iso(dt=None): return (dt or now()).isoformat(timespec="seconds")

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, config.PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${config.PBKDF2_ITERATIONS}${salt.hex()}${dk.hex()}"

def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iters, salt, digest = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iters))
        return algo == "pbkdf2_sha256" and hmac.compare_digest(dk.hex(), digest)
    except Exception:
        return False

# Used to keep login timing similar when the email does not exist.
DUMMY_HASH = hash_password(secrets.token_hex(8))

def _th(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

def create_session(conn, user_id, ip=""):
    token = secrets.token_urlsafe(32)
    exp = now() + timedelta(seconds=config.SESSION_TTL_SECONDS)
    conn.execute("INSERT INTO sessions (user_id, token_hash, created_at, expires_at, ip) VALUES (?,?,?,?,?)",
                 (user_id, _th(token), iso(), iso(exp), ip))
    return token

def user_for_token(conn, token):
    if not token: return None
    row = conn.execute("""SELECT u.id, u.full_name, u.email, u.phone, u.location, u.created_at, s.expires_at
                          FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash = ?""", (_th(token),)).fetchone()
    if not row: return None
    if row["expires_at"] < iso():
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_th(token),)); return None
    return row

def destroy_session(conn, token):
    if token: conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_th(token),))

def csrf_token(session_token: str) -> str:
    return hmac.new(config.SECRET_KEY, b"csrf:" + session_token.encode(), hashlib.sha256).hexdigest()

def check_csrf(session_token, header_value) -> bool:
    return bool(session_token and header_value) and hmac.compare_digest(csrf_token(session_token), header_value)

def token_from_cookie(header):
    if not header: return None
    c = SimpleCookie()
    try: c.load(header)
    except Exception: return None
    m = c.get(config.COOKIE_NAME)
    return m.value if m else None

def session_cookie(token, clear=False):
    parts = [f"{config.COOKIE_NAME}={'' if clear else token}", "Path=/", "HttpOnly", "SameSite=Lax",
             f"Max-Age={0 if clear else config.SESSION_TTL_SECONDS}"]
    if config.COOKIE_SECURE: parts.append("Secure")
    return "; ".join(parts)
