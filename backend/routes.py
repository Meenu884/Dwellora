"""API route table and handlers. Each handler returns (status, payload)."""
import json, re, time
from urllib.parse import urlparse
import auth, planner, validation as v
from database import now

class ApiError(Exception):
    def __init__(self, status, message, details=None):
        super().__init__(message); self.status, self.message, self.details = status, message, details

class Ctx:
    def __init__(self, conn, method, query, body, headers, ip, token, user):
        self.conn, self.method, self.query, self.body = conn, method, query, body
        self.headers, self.ip, self.token, self.user = headers, ip, token, user
        self.set_cookie = None

_FAILS = {}   # (ip, email) -> [count, first_ts]  (in-memory login throttling)
def _throttled(key):
    c = _FAILS.get(key)
    if c and time.time() - c[1] > 900: _FAILS.pop(key, None); return False
    return bool(c and c[0] >= 5)
def _fail(key):
    c = _FAILS.setdefault(key, [0, time.time()]); c[0] += 1

def _public_user(u):
    return {k: u[k] for k in ("id", "full_name", "email", "phone", "location", "created_at")}

def _id(s): return int(s)

# ---------- Auth ----------
def register(ctx, _):
    d = v.validate_register(ctx.body)
    if ctx.conn.execute("SELECT 1 FROM users WHERE email = ?", (d["email"],)).fetchone():
        raise ApiError(409, "An account with this email already exists.", {"email": "Email already registered."})
    t = now()
    cur = ctx.conn.execute("INSERT INTO users (full_name,email,password_hash,created_at,updated_at) VALUES (?,?,?,?,?)",
                           (d["full_name"], d["email"], auth.hash_password(d["password"]), t, t))
    token = auth.create_session(ctx.conn, cur.lastrowid, ctx.ip)
    ctx.set_cookie = auth.session_cookie(token)
    user = auth.user_for_token(ctx.conn, token)
    return 201, {"user": _public_user(user), "csrf": auth.csrf_token(token)}

def login(ctx, _):
    d = v.validate_login(ctx.body)
    key = (ctx.ip, d["email"])
    if _throttled(key): raise ApiError(429, "Too many failed attempts. Try again in 15 minutes.")
    row = ctx.conn.execute("SELECT id, password_hash FROM users WHERE email = ?", (d["email"],)).fetchone()
    ok = auth.verify_password(d["password"], row["password_hash"] if row else auth.DUMMY_HASH)
    if not row or not ok:
        _fail(key); raise ApiError(401, "Invalid email or password.")
    _FAILS.pop(key, None)
    token = auth.create_session(ctx.conn, row["id"], ctx.ip)
    ctx.set_cookie = auth.session_cookie(token)
    return 200, {"user": _public_user(auth.user_for_token(ctx.conn, token)), "csrf": auth.csrf_token(token)}

def logout(ctx, _):
    auth.destroy_session(ctx.conn, ctx.token)
    ctx.set_cookie = auth.session_cookie("", clear=True)
    return 200, {"message": "Logged out."}

def me(ctx, _):
    if not ctx.user: return 200, {"user": None, "csrf": None}
    return 200, {"user": _public_user(ctx.user), "csrf": auth.csrf_token(ctx.token)}

def update_me(ctx, _):
    d = v.validate_profile(ctx.body)
    ctx.conn.execute("UPDATE users SET full_name=?, phone=?, location=?, updated_at=? WHERE id=?",
                     (d["full_name"], d["phone"], d["location"], now(), ctx.user["id"]))
    row = ctx.conn.execute("SELECT id,full_name,email,phone,location,created_at FROM users WHERE id=?", (ctx.user["id"],)).fetchone()
    return 200, {"user": _public_user(row)}

# ---------- Projects ----------
def _project(row, full=True):
    out = {"id": row["id"], "name": row["name"], "status": row["status"], "progress": row["progress"],
           "created_at": row["created_at"], "updated_at": row["updated_at"]}
    if full: out["data"] = json.loads(row["data"])
    return out

def _own_project(ctx, pid):
    row = ctx.conn.execute("SELECT * FROM projects WHERE id=? AND user_id=?", (pid, ctx.user["id"])).fetchone()
    if not row: raise ApiError(404, "Project not found.")   # 404 for others' projects too: no id probing
    return row

def list_projects(ctx, _):
    rows = ctx.conn.execute("SELECT * FROM projects WHERE user_id=? ORDER BY updated_at DESC, id DESC", (ctx.user["id"],)).fetchall()
    return 200, {"projects": [_project(r) for r in rows]}

def create_project(ctx, _):
    meta = v.validate_project_meta(ctx.body)
    data = v.validate_project_data(ctx.body.get("data", {}))
    t = now()
    cur = ctx.conn.execute("INSERT INTO projects (user_id,name,status,progress,data,created_at,updated_at) VALUES (?,?,?,?,?,?,?)",
        (ctx.user["id"], meta["name"], meta.get("status", "Draft"), planner.progress(data), json.dumps(data), t, t))
    return 201, {"project": _project(_own_project(ctx, cur.lastrowid))}

def get_project(ctx, p): return 200, {"project": _project(_own_project(ctx, _id(p[0])))}

def update_project(ctx, p):
    row = _own_project(ctx, _id(p[0]))
    meta = v.validate_project_meta(ctx.body, partial=True)
    name, status, data = meta.get("name", row["name"]), meta.get("status", row["status"]), json.loads(row["data"])
    if "data" in ctx.body: data = v.validate_project_data(ctx.body["data"])
    ctx.conn.execute("UPDATE projects SET name=?, status=?, progress=?, data=?, updated_at=? WHERE id=? AND user_id=?",
        (name, status, planner.progress(data), json.dumps(data), now(), row["id"], ctx.user["id"]))
    return 200, {"project": _project(_own_project(ctx, row["id"]))}

def delete_project(ctx, p):
    row = _own_project(ctx, _id(p[0]))
    ctx.conn.execute("DELETE FROM projects WHERE id=? AND user_id=?", (row["id"], ctx.user["id"]))
    return 200, {"message": "Project deleted."}

# ---------- Catalogue ----------
def _rows(rows): return [dict(r) for r in rows]

def list_floorplans(ctx, _):
    q, where, args, e = ctx.query, [], [], {}
    if q.get("category"): where.append("category = ?"); args.append(q["category"][:20])
    for key, col, op in (("bedrooms", "bedrooms", "="), ("floors", "floors", "=")):
        if q.get(key):
            n = v.number(q[key], key, 1, 20, e, integer=True)
            if n is not None: where.append(f"{col} {op} ?"); args.append(n)
    if q.get("bathrooms"):
        n = v.number(q["bathrooms"], "bathrooms", 1, 20, e, integer=True)
        if n is not None: where.append("bathrooms >= ?"); args.append(n)
    if q.get("parking") in ("1", "true", "yes"): where.append("parking = 1")
    if q.get("budget"):
        n = v.number(q["budget"], "budget", 1, 100000, e)
        if n is not None: where.append("budget_lakh <= ?"); args.append(n)
    for key, col in (("plot_width", "plot_width"), ("plot_length", "plot_length"), ("plot_area", "plot_area")):
        if q.get(key):
            n = v.number(q[key], key, 1, 10_000_000, e)
            if n is not None: where.append(f"{col} <= ?"); args.append(n)   # plan must fit within the plot
    if e: raise ApiError(400, "Invalid filters.", e)
    sql = "SELECT * FROM floorplans" + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY budget_lakh, id"
    return 200, {"floorplans": _rows(ctx.conn.execute(sql, args).fetchall()),
                 "note": "Plot dimensions and area are in sq ft / ft. Plans shown fit within the plot you entered."}

def get_floorplan(ctx, p):
    r = ctx.conn.execute("SELECT * FROM floorplans WHERE id=?", (_id(p[0]),)).fetchone()
    if not r: raise ApiError(404, "Floor plan not found.")
    return 200, {"floorplan": dict(r)}

def list_designs(ctx, _):
    q, where, args = ctx.query, [], []
    if q.get("category"): where.append("category = ?"); args.append(q["category"][:50])
    if q.get("q"):
        where.append("(title LIKE ? OR description LIKE ?)"); s = f"%{q['q'][:60]}%"; args += [s, s]
    sql = "SELECT * FROM designs" + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY id"
    cats = [r[0] for r in ctx.conn.execute("SELECT DISTINCT category FROM designs ORDER BY category")]
    return 200, {"designs": _rows(ctx.conn.execute(sql, args).fetchall()), "categories": cats}

def list_materials(ctx, _):
    q, where, args = ctx.query, [], []
    if q.get("category"): where.append("category = ?"); args.append(q["category"][:50])
    if q.get("q"):
        where.append("(name LIKE ? OR description LIKE ?)"); s = f"%{q['q'][:60]}%"; args += [s, s]
    sql = "SELECT * FROM materials" + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY id"
    cats = [r[0] for r in ctx.conn.execute("SELECT DISTINCT category FROM materials ORDER BY category")]
    return 200, {"materials": _rows(ctx.conn.execute(sql, args).fetchall()), "categories": cats}

# ---------- Favorites ----------
TABLES = {"design": "designs", "floorplan": "floorplans", "material": "materials"}

def list_favorites(ctx, _):
    out = []
    for f in ctx.conn.execute("SELECT * FROM favorites WHERE user_id=? ORDER BY id DESC", (ctx.user["id"],)):
        item = ctx.conn.execute(f"SELECT * FROM {TABLES[f['item_type']]} WHERE id=?", (f["item_id"],)).fetchone()
        if item: out.append({"id": f["id"], "item_type": f["item_type"], "item_id": f["item_id"], "created_at": f["created_at"], "item": dict(item)})
    return 200, {"favorites": out}

def add_favorite(ctx, _):
    t, e = ctx.body.get("item_type"), {}
    if t not in v.FAV_TYPES: raise ApiError(400, "Invalid item type.", {"item_type": "Must be design, floorplan or material."})
    iid = v.number(ctx.body.get("item_id"), "item_id", 1, 10**9, e, integer=True)
    if e: raise ApiError(400, "Invalid item id.", e)
    if not ctx.conn.execute(f"SELECT 1 FROM {TABLES[t]} WHERE id=?", (iid,)).fetchone(): raise ApiError(404, "Item not found.")
    ex = ctx.conn.execute("SELECT id FROM favorites WHERE user_id=? AND item_type=? AND item_id=?", (ctx.user["id"], t, iid)).fetchone()
    if ex: return 200, {"favorite": {"id": ex["id"], "item_type": t, "item_id": iid}}
    cur = ctx.conn.execute("INSERT INTO favorites (user_id,item_type,item_id,created_at) VALUES (?,?,?,?)", (ctx.user["id"], t, iid, now()))
    return 201, {"favorite": {"id": cur.lastrowid, "item_type": t, "item_id": iid}}

def delete_favorite(ctx, p):
    cur = ctx.conn.execute("DELETE FROM favorites WHERE id=? AND user_id=?", (_id(p[0]), ctx.user["id"]))
    if cur.rowcount == 0: raise ApiError(404, "Favorite not found.")
    return 200, {"message": "Removed."}

# ---------- Contact & planner ----------
def contact(ctx, _):
    d = v.validate_contact(ctx.body)
    ctx.conn.execute("""INSERT INTO contact_messages (full_name,email,phone,location,plot_size,budget,house_type,message,created_at)
                        VALUES (?,?,?,?,?,?,?,?,?)""", (d["full_name"], d["email"], d["phone"], d["location"], d["plot_size"], d["budget"], d["house_type"], d["message"], now()))
    return 201, {"message": "Thank you! Your enquiry has been received."}

def generate(ctx, _):
    data = v.validate_project_data(ctx.body.get("data", {}))
    return 200, {"brief": planner.generate_brief(data), "progress": planner.progress(data)}

# (method, regex, handler, auth_required)
ROUTES = [
    ("POST", r"/api/register", register, False), ("POST", r"/api/login", login, False),
    ("POST", r"/api/logout", logout, True), ("GET", r"/api/me", me, False), ("PUT", r"/api/me", update_me, True),
    ("GET", r"/api/projects", list_projects, True), ("POST", r"/api/projects", create_project, True),
    ("GET", r"/api/projects/(\d+)", get_project, True), ("PUT", r"/api/projects/(\d+)", update_project, True),
    ("DELETE", r"/api/projects/(\d+)", delete_project, True),
    ("GET", r"/api/floorplans", list_floorplans, False), ("GET", r"/api/floorplans/(\d+)", get_floorplan, False),
    ("GET", r"/api/designs", list_designs, False), ("GET", r"/api/materials", list_materials, False),
    ("GET", r"/api/favorites", list_favorites, True), ("POST", r"/api/favorites", add_favorite, True),
    ("DELETE", r"/api/favorites/(\d+)", delete_favorite, True),
    ("POST", r"/api/contact", contact, False), ("POST", r"/api/planner/generate", generate, True),
]
COMPILED = [(m, re.compile(f"^{p}$"), h, a) for m, p, h, a in ROUTES]

def dispatch(ctx, path):
    path_matched = False
    for m, rx, handler, needs_auth in COMPILED:
        mt = rx.match(path)
        if not mt: continue
        path_matched = True
        if m != ctx.method: continue
        if ctx.method != "GET":
            if ctx.headers.get("Content-Type", "").split(";")[0].strip() != "application/json" and ctx.method != "DELETE":
                raise ApiError(415, "Content-Type must be application/json.")
            origin = ctx.headers.get("Origin")
            if origin:
                import config
                if urlparse(origin).netloc != ctx.headers.get("Host") and origin not in config.ALLOWED_ORIGINS:
                    raise ApiError(403, "Cross-origin request blocked.")
        if needs_auth:
            if not ctx.user: raise ApiError(401, "Please sign in to continue.")
            if ctx.method != "GET" and not auth.check_csrf(ctx.token, ctx.headers.get("X-CSRF-Token")):
                raise ApiError(403, "Invalid or missing CSRF token.")
        return handler(ctx, mt.groups())
    raise ApiError(405 if path_matched else 404, "Method not allowed." if path_matched else "Endpoint not found.")
