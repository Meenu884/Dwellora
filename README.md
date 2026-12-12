# Dwellora - AI Architecture & Dream Home Planner

**Imagine. Plan. Design. Build.**

Dwellora is a full-stack home planning website built with **only** HTML5, CSS3, vanilla JavaScript (ES6+), the Python standard library (`http.server`, `sqlite3`, `json`, `hashlib`, `hmac`, `secrets`, `pathlib`, `urllib.parse`, `datetime`) and SQLite. No frameworks, no npm, no `pip install`.

## Features
- Landing page, About, Contact, responsive navigation.
- **House design explorer**: 8 categories, search, filter, detail view, favorites.
- **Floor plan finder**: filter by plot size/area, bedrooms, bathrooms, floors, parking, budget; results come from the local SQLite database.
- **AI tools directory**: PlanFinder, Lexica AI, Arko AI, Hypar, Material Depot as *external links only*. No direct API integration is claimed; `frontend/js/api.js` has an `API.external` placeholder for future official APIs.
- **7-step planning wizard**: saves projects to SQLite and generates a rule-based preliminary planning brief (clearly stated as *not* a construction drawing or structural approval).
- **Visual gallery** of static illustrative previews and a clearly disabled "3D viewer - not available yet" panel. There is no fake 3D model.
- **Material explorer**: 10 categories, search, favorites, link to Material Depot.
- **Auth**: register, login, logout, profile; PBKDF2-HMAC-SHA256 with random salts; hashed session tokens; HttpOnly + SameSite cookies; CSRF protection.
- **Dashboard**: stats, recent projects, project CRUD (ownership enforced), saved designs/floor plans/favorites, profile, settings.

> Images are locally generated SVG illustrations so the project works offline. Replace them with real photography in `frontend/assets/images/` (keep the same file names, or update the `image` columns in the database seed).

## Technology stack
| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3 (Grid, Flexbox, media queries), Vanilla JS ES6+, Fetch API |
| Backend | Python 3 standard library, `http.server` |
| Database | SQLite3 |

## Folder structure
```
Dwellora/
├── frontend/   (11 HTML pages, css/, js/, assets/)
├── backend/    server.py routes.py database.py auth.py planner.py validation.py config.py
├── database/   dwellora.db (auto-created; git-ignored; never served)
├── requirements.txt   (no dependencies)
├── README.md
└── .gitignore
```

## Database design
| Table | Purpose / key columns |
|---|---|
| `users` | id, full_name, email (unique), password_hash (`pbkdf2_sha256$iters$salt$hash`), phone, location, created_at, updated_at |
| `sessions` | id, user_id → users, token_hash (SHA-256 of the cookie token, unique), created_at, expires_at, ip |
| `projects` | id, user_id → users, name, status, progress, data (JSON), created_at, updated_at |
| `floorplans` | id, title, category, bedrooms, bathrooms, floors, parking, plot_width/length/area, built_up, budget_lakh, ... |
| `favorites` | id, user_id → users, item_type (design/floorplan/material), item_id, created_at; unique per user+item |
| `contact_messages` | id, name, email, phone, location, plot_size, budget, house_type, message, created_at |
| `designs`, `materials` | Catalogue tables (extra) seeded on first run |

Foreign keys are enforced (`PRAGMA foreign_keys=ON`) with indexes on user ids, categories and bedrooms.

## API
All bodies are JSON. State-changing authenticated requests need the header `X-CSRF-Token` (returned by `/api/login`, `/api/register` and `/api/me`).

| Method & path | Auth | Description |
|---|---|---|
| POST `/api/register` | no | `full_name, email, password` → 201 |
| POST `/api/login` | no | `email, password` → 200 (sets cookie) |
| POST `/api/logout` | yes | Ends session |
| GET `/api/me` | no | Current user (`null` if signed out) + CSRF token |
| PUT `/api/me` | yes | Update profile |
| GET/POST `/api/projects` | yes | List / create (`name`, `data`) |
| GET/PUT/DELETE `/api/projects/{id}` | yes | Own projects only (404 otherwise) |
| GET `/api/floorplans` | no | Filters: `category, bedrooms, bathrooms, floors, parking, budget, plot_width, plot_length, plot_area` |
| GET `/api/floorplans/{id}` | no | One plan |
| GET `/api/designs`, `/api/materials` | no | Catalogue with `q` and `category` |
| GET/POST `/api/favorites`, DELETE `/api/favorites/{id}` | yes | `item_type`, `item_id` |
| POST `/api/contact` | no | Save enquiry |
| POST `/api/planner/generate` | yes | `{data}` → planning brief |

Status codes used: 200, 201, 400, 401, 403, 404, 405, 413, 415, 429, 500.

## Installation
1. Install the latest stable Python 3 from <https://www.python.org/downloads/> (tick "Add Python to PATH" on Windows).
2. Check it: `python --version` (use `python3 --version` on macOS/Linux; Python 3.9+ required).
3. Open the `Dwellora` folder in VS Code (`File → Open Folder`), then open the terminal (`Ctrl+``).

## Running
```
python backend/server.py
```
The database `database/dwellora.db` and all tables (plus sample designs, floor plans and materials) are created automatically on first run. Open <http://127.0.0.1:8000>. Stop with `Ctrl+C`.
Optional environment variables: `DWELLORA_HOST`, `DWELLORA_PORT`, `DWELLORA_DB`, `DWELLORA_ENV=production`, `DWELLORA_SECRET`, `DWELLORA_ALLOWED_ORIGINS`.

## Testing
**In the browser:** Register at `/register.html` (password: 8+ chars, upper, lower, digit) → you are signed in → open *Start Planning*, complete the wizard, click *Save Project* and *Generate Planning Brief* → check *My Projects* on the dashboard. Save a design on *Explore Designs*, a plan on *Floor Plans*, submit the *Contact* form.

**APIs with Python (no extra tools):**
```python
import urllib.request, json
r = urllib.request.urlopen("http://127.0.0.1:8000/api/floorplans?bedrooms=2")
print(json.load(r))
```
**With curl (Windows: use `curl.exe`):**
```
curl http://127.0.0.1:8000/api/designs
curl -c jar.txt -H "Content-Type: application/json" -d '{"full_name":"Test User","email":"t@example.com","password":"Strong123"}' http://127.0.0.1:8000/api/register
curl -b jar.txt http://127.0.0.1:8000/api/me      # copy the "csrf" value, then:
curl -b jar.txt -H "Content-Type: application/json" -H "X-CSRF-Token: <csrf>" -d '{"name":"Test","data":{"plot_width":30,"plot_length":40,"location":"Chennai","budget_total":5000000}}' http://127.0.0.1:8000/api/projects
```

## Security notes
- PBKDF2-HMAC-SHA256, 600,000 iterations, 16-byte random salt per password; constant-time comparison.
- Session tokens: `secrets.token_urlsafe(32)`; only the SHA-256 hash is stored; cookie is `HttpOnly; SameSite=Lax` (+ `Secure` when `DWELLORA_ENV=production`).
- CSRF: per-session HMAC token in `X-CSRF-Token` for authenticated writes, plus Origin check and JSON-only content type for all writes.
- Parameterized SQL everywhere; strict server-side validation; 64 KB body limit; login throttling (5 failures / 15 min per IP+email, in memory).
- Static server only serves whitelisted file types inside `frontend/`; resolves paths and rejects traversal and dotfiles; the `database/` folder is outside the web root.
- Headers: CSP (no inline scripts/styles), X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy, HSTS in production. CORS is same-origin only unless `DWELLORA_ALLOWED_ORIGINS` is set.
- The signing secret comes from `DWELLORA_SECRET` or an auto-generated git-ignored file `database/.secret`.
- **Production:** `http.server` is intended for development and small deployments. Put it behind a TLS-terminating reverse proxy (HTTPS), set `DWELLORA_ENV=production`, and back up the database.

## Future enhancements
Email verification and password reset, real photography and CDN, official PlanFinder/Arko/Hypar/Lexica API clients if available, a WebGL 3D viewer, admin panel for enquiries, PDF export of briefs, persistent rate limiting.
