"""Rule-based preliminary planning brief generator (no external AI service is called)."""
from datetime import datetime, timezone

SQFT = {"ft": 1.0, "m": 10.7639, "yd": 9.0}   # square unit -> sq ft
DISCLAIMER = ("This is a preliminary planning brief generated from the information you entered. It is NOT a "
              "construction-ready drawing, a structural engineering approval, or a statutory/municipal approval. "
              "Consult a licensed architect and structural engineer before construction.")
STEP_FIELDS = [["plot_width", "plot_length", "location"], ["house_type", "floors", "bedrooms", "bathrooms"],
               ["arch_style"], ["interior_style"], ["budget_total"], ["extras"]]

def plot_area_sqft(d):
    unit = d.get("plot_unit", "ft")
    area = d.get("plot_area") or (d.get("plot_width", 0) * d.get("plot_length", 0))
    return round(area * SQFT.get(unit, 1.0), 1)

def progress(d):
    done = 0
    for fields in STEP_FIELDS:
        if fields == ["extras"]: ok = "extras" in d
        else: ok = all(d.get(f) not in (None, "") for f in fields)
        done += ok
    return round(done / len(STEP_FIELDS) * 100)

def inr(n): 
    n = int(round(n)); s = str(n)
    if len(s) <= 3: return "₹" + s
    head, tail = s[:-3], s[-3:]; parts = []
    while len(head) > 2: parts.insert(0, head[-2:]); head = head[:-2]
    if head: parts.insert(0, head)
    return "₹" + ",".join(parts + [tail])

def generate_brief(d):
    area = plot_area_sqft(d)
    floors, beds, baths = d["floors"], d["bedrooms"], d["bathrooms"]
    coverage = 0.6 if area >= 1200 else 0.7
    footprint = area * coverage
    built_up = round(footprint * floors)
    total = d["budget_total"]
    cons = d.get("budget_construction") or round(total * 0.7)
    inter = d.get("budget_interior") or round(total * 0.2)
    contingency = max(total - cons - inter, 0)
    per_sqft = cons / built_up if built_up else 0
    rooms = [("Bedrooms", beds), ("Bathrooms", baths)]
    for label, key in (("Kitchen", "kitchen"), ("Living room", "living_room"), ("Dining room", "dining_room"), ("Covered parking", "parking")):
        rooms.append((label, "Yes" if d.get(key) else "No"))
    notes, risks = [], []
    extras = d.get("extras", [])
    if "Solar panels" in extras: notes.append("Reserve roof area and a clear shadow-free zone for rooftop solar; confirm load with a licensed electrician.")
    if "Rainwater harvesting" in extras: notes.append("Plan a rooftop catchment, filter and recharge pit or storage tank near a downpipe location.")
    if "Garden" in extras and area < 1000: notes.append("A small plot limits garden space; consider a front setback garden or planters on a terrace.")
    if "Terrace" in extras: notes.append("Plan a staircase headroom and waterproofing details for a usable terrace.")
    if "Home office" in extras: notes.append("Place the home office away from the main living area with natural light and a data/power point plan.")
    if "Balcony" in extras: notes.append("Balconies work best on the street or garden-facing side; check local projection rules.")
    if d.get("parking") and area < 800: risks.append("Parking on a plot under 800 sq ft may consume much of the ground floor.")
    if beds / max(floors, 1) > 3 and area < 1500: risks.append("Many bedrooms per floor on a compact plot may lead to small room sizes.")
    if per_sqft and per_sqft < 1500: risks.append("The construction budget per built-up sq ft looks low against typical ranges; obtain local contractor quotes.")
    if floors > 2: risks.append("Buildings above two floors usually need a structural engineer's soil and foundation study.")
    if not risks: risks.append("No major conflicts detected from the entered values. Local building rules still apply.")
    style = f"{d.get('arch_style') or 'Unspecified'} architecture with {d.get('interior_style') or 'unspecified'} interiors"
    return {
        "title": f"Preliminary Planning Brief - {d['house_type']} in {d['location']}",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "summary": f"A {floors}-floor {d['house_type'].lower()} with {beds} bedroom(s) and {baths} bathroom(s) on a plot of about {area:,.0f} sq ft, in {style}.",
        "plot": {"area_sqft": area, "assumed_coverage_percent": int(coverage * 100), "estimated_footprint_sqft": round(footprint),
                 "estimated_built_up_sqft": built_up},
        "rooms": [{"item": a, "value": b} for a, b in rooms],
        "budget": {"total": inr(total), "construction": inr(cons), "interior": inr(inter), "contingency_and_other": inr(contingency),
                   "construction_per_sqft": inr(per_sqft) if per_sqft else "n/a", "currency": "INR"},
        "style": {"architecture": d.get("arch_style") or "Not selected", "interior": d.get("interior_style") or "Not selected"},
        "additional_requirements": extras,
        "recommendations": notes or ["Add optional features (garden, terrace, solar) to receive tailored suggestions."],
        "risks": risks,
        "next_steps": ["Confirm plot boundaries, setbacks and permissible FSI/FAR with the local authority.",
                       "Hire a licensed architect to prepare drawings.", "Commission a soil test and structural design.",
                       "Collect itemised quotes from contractors.", "Apply for municipal building plan approval."],
        "disclaimer": DISCLAIMER,
    }
