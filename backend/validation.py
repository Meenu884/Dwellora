"""Server-side input validation. Every function returns cleaned values or raises ValidationError."""
import re

class ValidationError(Exception):
    def __init__(self, errors):
        super().__init__("Validation failed")
        self.errors = errors if isinstance(errors, dict) else {"_": str(errors)}

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^[0-9+\-\s()]{7,20}$")

HOUSE_TYPES = ["Independent House", "Duplex", "Villa", "Apartment", "Row House"]
ARCH_STYLES = ["Modern", "Traditional", "Contemporary", "Minimalist", "Luxury"]
INTERIOR_STYLES = ["Modern", "Scandinavian", "Industrial", "Minimalist", "Traditional"]
UNITS = ["ft", "m", "yd"]
EXTRAS = ["Garden", "Balcony", "Terrace", "Home office", "Solar panels", "Rainwater harvesting"]
STATUSES = ["Draft", "In progress", "Completed"]
FAV_TYPES = ["design", "floorplan", "material"]

def text(v, field, min_len=0, max_len=200, required=True, errors=None):
    v = "" if v is None else str(v).strip()
    if not v:
        if required and errors is not None: errors[field] = "This field is required."
        return v
    if len(v) < min_len and errors is not None: errors[field] = f"Must be at least {min_len} characters."
    if len(v) > max_len and errors is not None: errors[field] = f"Must be at most {max_len} characters."
    if any(ord(c) < 32 and c not in "\n\r\t" for c in v) and errors is not None: errors[field] = "Contains invalid characters."
    return v

def number(v, field, lo, hi, errors, required=True, integer=False):
    if v in (None, ""):
        if required: errors[field] = "This field is required."
        return None
    try:
        n = float(v)
        if n != n or n in (float("inf"), float("-inf")): raise ValueError
    except (TypeError, ValueError):
        errors[field] = "Must be a number."; return None
    if n < lo or n > hi:
        errors[field] = f"Must be between {lo:g} and {hi:g}."; return None
    return int(n) if integer else n

def validate_password(pw):
    errs = []
    if not isinstance(pw, str) or len(pw) < 8: errs.append("at least 8 characters")
    if isinstance(pw, str):
        if len(pw) > 128: errs.append("at most 128 characters")
        if not re.search(r"[a-z]", pw): errs.append("a lowercase letter")
        if not re.search(r"[A-Z]", pw): errs.append("an uppercase letter")
        if not re.search(r"\d", pw): errs.append("a digit")
    return errs

def validate_register(b):
    e = {}
    name = text(b.get("full_name"), "full_name", 2, 80, True, e)
    email = text(b.get("email"), "email", 5, 120, True, e).lower()
    if email and not EMAIL_RE.match(email): e["email"] = "Enter a valid email address."
    pw = b.get("password")
    pe = validate_password(pw)
    if pe: e["password"] = "Password needs " + ", ".join(pe) + "."
    if e: raise ValidationError(e)
    return {"full_name": name, "email": email, "password": pw}

def validate_login(b):
    e = {}
    email = text(b.get("email"), "email", 3, 120, True, e).lower()
    pw = b.get("password")
    if not isinstance(pw, str) or not pw or len(pw) > 128: e["password"] = "Password is required."
    if e: raise ValidationError(e)
    return {"email": email, "password": pw}

def validate_profile(b):
    e = {}
    name = text(b.get("full_name"), "full_name", 2, 80, True, e)
    phone = text(b.get("phone"), "phone", 0, 20, False, e)
    if phone and not PHONE_RE.match(phone): e["phone"] = "Enter a valid phone number."
    loc = text(b.get("location"), "location", 0, 100, False, e)
    if e: raise ValidationError(e)
    return {"full_name": name, "phone": phone, "location": loc}

def validate_contact(b):
    e = {}
    d = {
        "full_name": text(b.get("full_name"), "full_name", 2, 80, True, e),
        "email": text(b.get("email"), "email", 5, 120, True, e).lower(),
        "phone": text(b.get("phone"), "phone", 0, 20, False, e),
        "location": text(b.get("location"), "location", 0, 100, False, e),
        "plot_size": text(b.get("plot_size"), "plot_size", 0, 50, False, e),
        "budget": text(b.get("budget"), "budget", 0, 50, False, e),
        "house_type": text(b.get("house_type"), "house_type", 0, 50, False, e),
        "message": text(b.get("message"), "message", 10, 2000, True, e),
    }
    if d["email"] and not EMAIL_RE.match(d["email"]): e["email"] = "Enter a valid email address."
    if d["phone"] and not PHONE_RE.match(d["phone"]): e["phone"] = "Enter a valid phone number."
    if e: raise ValidationError(e)
    return d

def validate_project_data(d, partial=False):
    """Validate wizard data. Unknown keys are dropped."""
    if not isinstance(d, dict): raise ValidationError({"data": "Project data must be an object."})
    e, out = {}, {}
    def has(k): return d.get(k) not in (None, "")
    if has("plot_width") or not partial: out["plot_width"] = number(d.get("plot_width"), "plot_width", 1, 10000, e, not partial)
    if has("plot_length") or not partial: out["plot_length"] = number(d.get("plot_length"), "plot_length", 1, 10000, e, not partial)
    if has("plot_area"): out["plot_area"] = number(d.get("plot_area"), "plot_area", 1, 10_000_000, e, False)
    out["plot_unit"] = d.get("plot_unit", "ft")
    if out["plot_unit"] not in UNITS: e["plot_unit"] = "Choose ft, m or yd."
    out["location"] = text(d.get("location"), "location", 2, 100, not partial, e)
    ht = d.get("house_type", "Independent House")
    if ht not in HOUSE_TYPES: e["house_type"] = "Invalid house type."
    out["house_type"] = ht
    out["floors"] = number(d.get("floors", 1), "floors", 1, 5, e, True, True)
    out["bedrooms"] = number(d.get("bedrooms", 2), "bedrooms", 1, 10, e, True, True)
    out["bathrooms"] = number(d.get("bathrooms", 2), "bathrooms", 1, 10, e, True, True)
    for k in ("kitchen", "living_room", "dining_room", "parking"):
        out[k] = bool(d.get(k, False))
    for k, allowed in (("arch_style", ARCH_STYLES), ("interior_style", INTERIOR_STYLES)):
        v = d.get(k, "")
        if v and v not in allowed: e[k] = "Invalid choice."
        out[k] = v
    out["budget_total"] = number(d.get("budget_total"), "budget_total", 100000, 10**10, e, not partial)
    out["budget_construction"] = number(d.get("budget_construction"), "budget_construction", 0, 10**10, e, False)
    out["budget_interior"] = number(d.get("budget_interior"), "budget_interior", 0, 10**10, e, False)
    bt, bc, bi = out["budget_total"], out["budget_construction"] or 0, out["budget_interior"] or 0
    if bt and bc + bi > bt: e["budget_construction"] = "Construction + interior budget cannot exceed the total budget."
    extras = d.get("extras", [])
    if not isinstance(extras, list) or any(x not in EXTRAS for x in extras): e["extras"] = "Invalid additional requirements."
    out["extras"] = sorted(set(extras)) if isinstance(extras, list) else []
    if e: raise ValidationError(e)
    return out

def validate_project_meta(b, partial=False):
    e, out = {}, {}
    if "name" in b or not partial:
        out["name"] = text(b.get("name"), "name", 2, 80, True, e)
    if "status" in b:
        if b["status"] not in STATUSES: e["status"] = "Invalid status."
        out["status"] = b["status"]
    if e: raise ValidationError(e)
    return out
