"""SQLite connection management, schema creation and seed data."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL, phone TEXT DEFAULT '', location TEXT DEFAULT '',
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  token_hash TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL, expires_at TEXT NOT NULL, ip TEXT DEFAULT '');
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE TABLE IF NOT EXISTS projects (
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  name TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Draft', progress INTEGER NOT NULL DEFAULT 0,
  data TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_projects_user ON projects(user_id, updated_at);
CREATE TABLE IF NOT EXISTS floorplans (
  id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, category TEXT NOT NULL,
  bedrooms INTEGER NOT NULL, bathrooms INTEGER NOT NULL, floors INTEGER NOT NULL, parking INTEGER NOT NULL,
  plot_width REAL NOT NULL, plot_length REAL NOT NULL, plot_area REAL NOT NULL, built_up REAL NOT NULL,
  budget_lakh REAL NOT NULL, description TEXT NOT NULL, image TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_floorplans_cat ON floorplans(category);
CREATE INDEX IF NOT EXISTS idx_floorplans_beds ON floorplans(bedrooms);
CREATE TABLE IF NOT EXISTS designs (
  id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL,
  bedrooms INTEGER NOT NULL, area_sqft INTEGER NOT NULL, budget_lakh REAL NOT NULL, image TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_designs_cat ON designs(category);
CREATE TABLE IF NOT EXISTS materials (
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL,
  best_for TEXT NOT NULL, swatch TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_materials_cat ON materials(category);
CREATE TABLE IF NOT EXISTS favorites (
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  item_type TEXT NOT NULL CHECK (item_type IN ('design','floorplan','material')), item_id INTEGER NOT NULL,
  created_at TEXT NOT NULL, UNIQUE (user_id, item_type, item_id));
CREATE INDEX IF NOT EXISTS idx_fav_user ON favorites(user_id);
CREATE TABLE IF NOT EXISTS contact_messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT DEFAULT '',
  location TEXT DEFAULT '', plot_size TEXT DEFAULT '', budget TEXT DEFAULT '', house_type TEXT DEFAULT '',
  message TEXT NOT NULL, created_at TEXT NOT NULL);
"""

def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")

def connect():
    conn = sqlite3.connect(config.DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

@contextmanager
def db():
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback(); raise
    finally:
        conn.close()

CATS = ["Modern House", "Traditional Indian House", "Luxury Villa", "Contemporary House", "Duplex House",
        "Minimalist House", "Budget-Friendly House", "Eco-Friendly House"]
IMG = dict(zip(CATS, ["modern", "traditional", "villa", "contemporary", "duplex", "minimalist", "budget", "eco"]))
DESIGN_SEED = [
 ("Glass Edge Residence", 0, "Clean lines, flat roof and large glazing with a double-height living area.", 3, 2200, 85),
 ("Urban Cube House", 0, "Compact cubic massing with cantilevered balcony and vertical fins for shade.", 3, 1800, 60),
 ("Chettinad Courtyard Home", 1, "Central courtyard, deep verandahs and pitched tiled roofs inspired by Tamil heritage.", 4, 3000, 120),
 ("Agraharam Row Home", 1, "Narrow-frontage plan with thinnai seating, courtyard light well and clay-tile roof.", 3, 1600, 55),
 ("Palm Crest Villa", 2, "Resort-style villa with infinity-edge pool deck, home theatre and guest suite.", 5, 5200, 300),
 ("Marble Terrace Villa", 2, "Grand entrance portico, colonnaded terrace and landscaped forecourt.", 4, 4500, 240),
 ("Skyline Contemporary", 3, "Mixed materials, staggered volumes and a green roof over the garage.", 4, 2800, 110),
 ("Courtyard Contemporary", 3, "L-shaped plan wrapping a private garden with sliding glass walls.", 3, 2100, 80),
 ("Twin-Level Duplex", 4, "Two independent floors with separate entrances and shared terrace garden.", 4, 2400, 90),
 ("Corner Plot Duplex", 4, "Corner-plot duplex with wrap-around balconies and cross ventilation.", 4, 2600, 100),
 ("Pure Form Minimal", 5, "Monochrome palette, concealed storage and a calm open-plan interior.", 2, 1400, 48),
 ("Zen Box House", 5, "Single-storey minimalist home with internal garden and timber accents.", 3, 1700, 62),
 ("Smart Budget 2BHK", 6, "Efficient 2BHK layout with minimal circulation and standard-size materials.", 2, 900, 28),
 ("Starter Family Home", 6, "Expandable ground-plus-one plan that lets you build the upper floor later.", 3, 1200, 38),
 ("Solar Haven", 7, "Passive cooling, rooftop solar, rainwater harvesting and locally sourced materials.", 3, 1900, 75),
 ("Earthen Eco Home", 7, "Compressed stabilised earth blocks, lime plaster and a vegetated roof.", 3, 1500, 52),
]
FLOOR_SEED = [
 ("Compact 1BHK Starter", "1 BHK", 1, 1, 1, 0, 20, 30, 600, 480, 14, "Efficient 1BHK with open kitchen and a small utility balcony."),
 ("1BHK with Study Nook", "1 BHK", 1, 1, 1, 0, 25, 30, 750, 620, 18, "1BHK with a flexible study corner and cross ventilation."),
 ("Classic 2BHK", "2 BHK", 2, 2, 1, 1, 30, 40, 1200, 950, 30, "2BHK with car porch, attached master bath and separate dining."),
 ("2BHK East-Facing", "2 BHK", 2, 2, 1, 1, 30, 50, 1500, 1100, 36, "East-facing 2BHK with pooja nook and rear utility."),
 ("Family 3BHK", "3 BHK", 3, 3, 1, 1, 40, 60, 2400, 1700, 58, "Single-floor 3BHK with large living room and covered parking."),
 ("3BHK Ground + One", "3 BHK", 3, 3, 2, 1, 30, 40, 1200, 1900, 62, "Compact footprint with bedrooms upstairs and a staircase void."),
 ("Spacious 4BHK", "4 BHK", 4, 4, 2, 1, 40, 60, 2400, 3000, 110, "Four bedrooms, home office and a double-height entrance."),
 ("4BHK Corner Home", "4 BHK", 4, 3, 2, 1, 50, 60, 3000, 3200, 120, "Corner-plot plan with wrap-around verandah and garden."),
 ("Urban Duplex 3BHK", "Duplex", 3, 3, 2, 1, 30, 50, 1500, 2200, 85, "Duplex with open terrace and separate guest room."),
 ("Duplex 4BHK Premium", "Duplex", 4, 4, 2, 1, 40, 60, 2400, 3400, 135, "Premium duplex with family lounge and balcony on both floors."),
 ("Courtyard Villa", "Villa", 4, 5, 2, 1, 60, 80, 4800, 4200, 220, "Villa around a central courtyard with a pool deck."),
 ("Grand Villa 5BHK", "Villa", 5, 6, 3, 1, 80, 100, 8000, 6500, 380, "Three-floor villa with lift provision, theatre room and terrace garden."),
]
MAT_SEED = [
 ("Italian-look Vitrified Floor", "Flooring", "Durable polished surface that mimics marble with low maintenance.", "Living rooms, lobbies", "#e8e2d6"),
 ("Engineered Wood Flooring", "Flooring", "Warm wood look with dimensional stability; avoid wet areas.", "Bedrooms, studies", "#b98b5e"),
 ("Anti-skid Ceramic Tiles", "Tiles", "Textured tiles with good slip resistance for wet and outdoor zones.", "Balconies, bathrooms", "#9fa6a0"),
 ("Large-format Porcelain Tiles", "Tiles", "Few grout lines and low water absorption for a seamless look.", "Living areas, kitchens", "#d9d5cc"),
 ("Lime Plaster Finish", "Wall finishes", "Breathable, natural finish suited to warm climates.", "Interior and exterior walls", "#efe6d5"),
 ("Textured Wall Panels", "Wall finishes", "Decorative panels that add depth to feature walls.", "Feature walls", "#a99a86"),
 ("Low-VOC Emulsion Paint", "Paints", "Washable interior paint with low odour for healthier indoor air.", "Bedrooms, living rooms", "#f2efe8"),
 ("Weatherproof Exterior Paint", "Paints", "UV and algae resistant coating for monsoon-exposed facades.", "Exterior walls", "#c9b79c"),
 ("Teak Veneer Door", "Doors", "Classic timber look with a stable engineered core.", "Main and bedroom doors", "#8a5a34"),
 ("Flush Door with Laminate", "Doors", "Budget-friendly doors in many finishes.", "Interior rooms", "#c8b49a"),
 ("Aluminium Sliding Window", "Windows", "Slim frames with smooth sliding and good weather sealing.", "Living rooms, bedrooms", "#7c8a91"),
 ("uPVC Casement Window", "Windows", "Corrosion-proof frames with good thermal and sound insulation.", "Coastal and urban homes", "#e5e8e8"),
 ("Warm LED Cove Lighting", "Lighting", "Energy-saving indirect lighting for ceilings and coves.", "Living rooms, bedrooms", "#f3d9a0"),
 ("Pendant Statement Lights", "Lighting", "Decorative focal lighting above dining and islands.", "Dining, entrance", "#d1a860"),
 ("Quartz Kitchen Countertop", "Kitchen materials", "Non-porous, scratch-resistant engineered stone surface.", "Kitchen counters", "#d8d4cc"),
 ("Modular Marine-ply Cabinets", "Kitchen materials", "Moisture-resistant carcasses with laminate or acrylic shutters.", "Modular kitchens", "#b79b7b"),
 ("Matte Bathroom Wall Tiles", "Bathroom materials", "Easy-to-clean matte tiles that hide water spots.", "Bathroom walls", "#aab5b3"),
 ("Rain Shower Fittings", "Bathroom materials", "Stainless steel or brass fittings with quality finishes.", "Bathrooms", "#b8bcc0"),
 ("Natural Stone Cladding", "Exterior finishes", "Textured stone for plinths and feature elevations.", "Facades, compound walls", "#8b8478"),
 ("Fibre-cement Facade Boards", "Exterior finishes", "Lightweight, weather-resistant boards in wood-like textures.", "Facades, soffits", "#a58f74"),
]

def init_db():
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        t = now()
        if conn.execute("SELECT COUNT(*) FROM designs").fetchone()[0] == 0:
            conn.executemany("INSERT INTO designs (title,category,description,bedrooms,area_sqft,budget_lakh,image,created_at) VALUES (?,?,?,?,?,?,?,?)",
                [(n, CATS[c], d, b, a, bg, f"assets/images/design-{IMG[CATS[c]]}.svg", t) for n, c, d, b, a, bg in DESIGN_SEED])
        if conn.execute("SELECT COUNT(*) FROM floorplans").fetchone()[0] == 0:
            conn.executemany("""INSERT INTO floorplans (title,category,bedrooms,bathrooms,floors,parking,plot_width,plot_length,plot_area,built_up,budget_lakh,description,image,created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                [(*r, "assets/images/floorplan.svg", t) for r in FLOOR_SEED])
        if conn.execute("SELECT COUNT(*) FROM materials").fetchone()[0] == 0:
            conn.executemany("INSERT INTO materials (name,category,description,best_for,swatch,created_at) VALUES (?,?,?,?,?,?)",
                [(*r, t) for r in MAT_SEED])
        conn.commit()
    finally:
        conn.close()
