"""SQLite-database: schema en voorbeelddata voor Interstellar Travel."""
import hashlib
import sqlite3
from pathlib import Path

import config

DB_PATH = Path(__file__).parent / "interstellar.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS destinations (
    id INTEGER PRIMARY KEY,
    slug TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    region TEXT NOT NULL,
    description TEXT NOT NULL,
    distance TEXT NOT NULL,
    status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS flights (
    id INTEGER PRIMARY KEY,
    code TEXT UNIQUE NOT NULL,
    destination TEXT NOT NULL,
    departs TEXT NOT NULL,
    duration TEXT NOT NULL,
    price INTEGER NOT NULL,
    seats INTEGER NOT NULL,
    kind TEXT NOT NULL,
    bookable INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY,
    reference TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    flight_code TEXT NOT NULL,
    created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS old_bookings (
    id INTEGER PRIMARY KEY,
    reference TEXT NOT NULL,
    passenger TEXT NOT NULL,
    flight_code TEXT NOT NULL,
    status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS administrators (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS launches (
    id INTEGER PRIMARY KEY,
    rocket TEXT NOT NULL,
    route TEXT NOT NULL,
    launch_window TEXT NOT NULL,
    pad TEXT NOT NULL,
    status TEXT NOT NULL,
    payload TEXT NOT NULL,
    auth_hash TEXT
);
CREATE TABLE IF NOT EXISTS db_access_codes (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    code TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS crew_members (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL
);
"""

DESTINATIONS = [
    ("aurora", "Aurora Station", "Noordelijk halfrond",
     "Hoofdstad van de planeet met sterrenhemelterrassen en de grootste markt.", "0,4 uur", "open"),
    ("halcyon", "Halcyon Dome", "Oostelijke vlakte",
     "Rustige woonkoepel met kassen, parken en uitzicht op de kristalvelden.", "0,6 uur", "open"),
    ("vesper", "Vesper Ridge", "Westelijke bergrug",
     "Observatorium en radiotelescopen, ideaal voor sterrenkijkers.", "0,9 uur", "open"),
    ("lumen", "Lumen Colony", "Zuidelijk halfrond",
     "Gloeiende ijsvelden en de beste uitzichten bij nacht.", "1,1 uur", "open"),
    ("cobalt", "Cobalt Mines", "Achterzijde",
     "Mijnbouwpost; alleen toegankelijk met rondleiding.", "1,5 uur", "open"),
    ("polaris", "Polaris Outpost", "Zuidpool",
     "Tweede lanceerplek en vrachthaven voor lange routes.", "1,8 uur", "open"),
    ("kepra", "Kepra Relay", "Maan Kepra",
     "Relaisstation op de maan. Tijdelijk gesloten voor passagiers.", "3,2 uur", "gesloten"),
]

FLIGHTS = [
    ("IT-101", "Aurora Station", "Elke dag 08:00", "0,4 uur", 120, 42, "passagier", 1),
    ("IT-102", "Halcyon Dome", "Elke dag 11:30", "0,6 uur", 150, 30, "passagier", 1),
    ("IT-103", "Vesper Ridge", "Ma / Wo / Vr 14:00", "0,9 uur", 190, 18, "passagier", 1),
    ("IT-104", "Lumen Colony", "Di / Do 16:45", "1,1 uur", 240, 24, "passagier", 1),
    ("IT-105", "Polaris Outpost", "Za 06:00", "1,8 uur", 360, 12, "passagier", 1),
    ("IT-999", "Onbekend (gesloten vracht)", "Niet openbaar", "—", 0, 0, "vracht", 0),
]

OLD_BOOKINGS = [
    ("OB-0412", "J. de Vries", "IT-101", "afgerond"),
    ("OB-0413", "M. Okafor", "IT-103", "afgerond"),
    ("OB-0414", "S. Lindqvist", "IT-102", "geannuleerd"),
    ("OB-0415", "R. Haddad", "IT-104", "afgerond"),
    ("OB-0416", "T. Nakamura", "IT-101", "afgerond"),
]

_NOISE_FIRST_NAMES = ["J.", "M.", "S.", "R.", "T.", "A.", "K.", "L.", "D.", "N.", "P.", "E."]
_NOISE_LAST_NAMES = [
    "de Vries", "Okafor", "Lindqvist", "Haddad", "Nakamura", "Bakker", "Moreau", "Singh",
    "Petrova", "Almeida", "Jansen", "Kowalski", "Mustafa", "Lindberg", "Chen", "Dubois",
]
_NOISE_STATUSES_BOOKING = ["afgerond", "geannuleerd"]


def _noise_bookings(count):
    """Veel (nep) boekingen als ruis, zodat de boekingentabel ook niet in één
    scherm past."""
    out = []
    bookable_codes = [f[0] for f in FLIGHTS if f[7]]
    for i in range(count):
        first = _NOISE_FIRST_NAMES[i % len(_NOISE_FIRST_NAMES)]
        last = _NOISE_LAST_NAMES[(i // len(_NOISE_FIRST_NAMES)) % len(_NOISE_LAST_NAMES)]
        code = bookable_codes[i % len(bookable_codes)]
        out.append((f"IT-{9000 + i}", f"{first} {last}", f"{first.lower()}{i}@mailbox.example",
                     code))
    return out

_NOISE_ROUTES = ["Aurora Station", "Halcyon Dome", "Vesper Ridge", "Lumen Colony", "Cobalt Mines", "Polaris Outpost"]
_NOISE_PADS = ["Pad A", "Pad B", "Pad C", "Pad D"]
_NOISE_TIMES = ["05:00", "06:30", "08:00", "09:15", "11:30", "13:00", "14:45", "16:00", "18:30", "20:15", "22:00"]
_NOISE_DAYS = ["dagelijks", "ma/wo/vr", "di/do", "weekend", "zaterdag", "zondag", "werkdagen"]
_NOISE_STATUSES = ["gepland", "aan boord", "klaar voor lancering", "wacht op weerbevestiging", "afgerond"]
_NOISE_PAYLOADS = ["Passagiers", "Vracht", "Vracht + passagiers", "Post", "Wetenschappelijke apparatuur"]


def _noise_launches(count, start=0):
    """Vult de tabel met routine-lanceringen (geen kwetsbaarheid) als ruis, zodat
    IT-999 Kepra niet simpelweg bovenaan een kort lijstje staat. Krijgt ook een
    decoy-hash (geen vlag erachter) zodat "heeft een hash" geen manier is om
    'm eruit te pikken."""
    out = []
    for i in range(start, start + count):
        route = _NOISE_ROUTES[i % len(_NOISE_ROUTES)]
        rocket = f"IT-{200 + i:03d} {route.split()[0]}"
        out.append((
            rocket,
            f"Launch Base → {route}",
            f"{_NOISE_DAYS[(i // len(_NOISE_TIMES)) % len(_NOISE_DAYS)]} {_NOISE_TIMES[i % len(_NOISE_TIMES)]}",
            _NOISE_PADS[i % len(_NOISE_PADS)],
            _NOISE_STATUSES[i % len(_NOISE_STATUSES)],
            _NOISE_PAYLOADS[i % len(_NOISE_PAYLOADS)],
            hashlib.md5(f"decoy-{rocket}-{i}".encode()).hexdigest(),
        ))
    return out


LAUNCHES = (
    _noise_launches(350, start=0)
    + [
        ("IT-01 Voyager", "Launch Base → Aurora Station", "dagelijks 08:00", "Pad A", "gepland", "Passagiers", None),
        ("IT-02 Halcyon", "Launch Base → Halcyon Dome", "dagelijks 11:30", "Pad A", "gepland", "Passagiers", None),
        ("IT-04 Polaris", "Launch Base → Polaris Outpost", "zaterdag 06:00", "Pad B", "gepland",
         "Vracht + passagiers", None),
    ]
    + _noise_launches(400, start=350)
    + [
        ("IT-999 Kepra", "Launch Base → Kepra Relay", "GECLASSIFICEERD", "Pad A (nacht)",
         "wacht op autorisatie",
         "Gesloten vracht.", config.LAUNCH_CODE_HASH),
    ]
    + _noise_launches(400, start=750)
)


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _migrate(conn):
    """Voegt kolommen toe die in een eerdere versie van het schema nog niet bestonden."""
    cols = [r["name"] for r in conn.execute("PRAGMA table_info(launches)").fetchall()]
    if "auth_hash" not in cols:
        conn.execute("ALTER TABLE launches ADD COLUMN auth_hash TEXT")


def init_db():
    conn = connect()
    conn.executescript(SCHEMA)
    _migrate(conn)
    if conn.execute("SELECT COUNT(*) FROM administrators").fetchone()[0] == 0:
        conn.execute("INSERT INTO administrators (username, password) VALUES (?, ?)",
                     (config.ADMIN_USER, config.ADMIN_PASSWORD))
    if conn.execute("SELECT COUNT(*) FROM db_access_codes").fetchone()[0] == 0:
        conn.execute("INSERT INTO db_access_codes (username, code) VALUES (?, ?)",
                     (config.ADMIN_USER, config.DB_ACCESS_CODE))
    if conn.execute("SELECT COUNT(*) FROM crew_members").fetchone()[0] == 0:
        conn.execute("INSERT INTO crew_members (username, password) VALUES (?, ?)",
                     (config.CREW_USER, config.CREW_PASSWORD))
    if conn.execute("SELECT COUNT(*) FROM destinations").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO destinations (slug, name, region, description, distance, status)"
            " VALUES (?,?,?,?,?,?)", DESTINATIONS)
        conn.executemany(
            "INSERT INTO flights (code, destination, departs, duration, price, seats, kind, bookable)"
            " VALUES (?,?,?,?,?,?,?,?)", FLIGHTS)
        conn.executemany(
            "INSERT INTO old_bookings (reference, passenger, flight_code, status) VALUES (?,?,?,?)",
            OLD_BOOKINGS)
    if conn.execute("SELECT COUNT(*) FROM launches").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO launches (rocket, route, launch_window, pad, status, payload, auth_hash)"
            " VALUES (?,?,?,?,?,?,?)", LAUNCHES)
    if conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO bookings (reference, name, email, flight_code) VALUES (?,?,?,?)",
            _noise_bookings(300))
    conn.commit()
    conn.close()
