"""Interstellar Travel: Flask-backend voor de TryHackMe-room.

Routes
  /                      React-site (dist), met SPA-fallback
  /api/...               JSON voor vluchten, bestemmingen, boekingen, crew-login (dwaalspoor,
                         ook via SQL-injectie te omzeilen)
  /ops-notes             interne notities met admin-inloggegevens in de JS-broncode (kwetsbaarheid 1)
  /admin                 inlogpagina voor administrators (ook via SQL-injectie te omzeilen)
  /admin/panel           adminpaneel (vlag 1: FLAG_ADMIN)
  /admin/database        database met toegangscode (echte code, of via SQL-injectie)
  /admin/database/launch raketlancering met de (gehashte) lanceercode
  /robots.txt            hint naar /ops-notes
"""
import gzip
import hashlib
import mimetypes
import secrets
from functools import lru_cache, wraps
from pathlib import Path

from flask import (Flask, Response, abort, jsonify, redirect, render_template,
                   request, send_from_directory, session, url_for)
from flask_compress import Compress

import config
import db

BASE = Path(__file__).parent
DIST = BASE.parent / "website" / "dist"

LAUNCH_PAGE_SIZE = 40
BOOKING_PAGE_SIZE = 25
CREW_PHOTO_NAME = "crew.svg"

app = Flask(__name__, static_folder=str(BASE / "static"), static_url_path="/static")
app.secret_key = config.SECRET_KEY
# De site stuurt een paar MB aan JS/3D-model mee; zonder compressie duurt het
# laden van die bestanden lang op een VM met een trage (virtuele) netwerkadapter.
app.config["COMPRESS_MIMETYPES"] = [
    "text/html", "text/css", "text/plain", "application/javascript",
    "application/json", "model/gltf-binary", "application/octet-stream",
]
Compress(app)
db.init_db()


def install_team_image():
    """Zet de crewfoto neer (gewone, vaste bestandsnaam - geen inloggegevens erin)."""
    target_dir = BASE / "static" / "team"
    target_dir.mkdir(parents=True, exist_ok=True)
    for old in target_dir.glob("*.svg"):
        old.unlink()
    (target_dir / CREW_PHOTO_NAME).write_bytes((BASE / "assets" / "team_photo.svg").read_bytes())


install_team_image()


def rows(query, args=()):
    conn = db.connect()
    try:
        return [dict(r) for r in conn.execute(query, args).fetchall()]
    finally:
        conn.close()


# ---------------------------------------------------------------- publieke API

@app.get("/api/flights")
def api_flights():
    return jsonify(rows("SELECT code, destination, departs, duration, price, seats, kind, bookable "
                        "FROM flights ORDER BY id"))


@app.get("/api/destinations")
def api_destinations():
    return jsonify(rows("SELECT * FROM destinations ORDER BY id"))


@app.get("/api/about")
def api_about():
    return jsonify(team_image=f"/static/team/{CREW_PHOTO_NAME}")


MANIFEST_DIR = BASE / "bookings"


def write_manifest(reference, name, email, code):
    """Zet het boekingsbestand neer dat de speler straks via de downloadlink ophaalt."""
    MANIFEST_DIR.mkdir(exist_ok=True)
    (MANIFEST_DIR / f"{reference}.txt").write_text(
        "INTERSTELLAR TRAVEL - BOEKINGSBESTAND\n"
        f"Referentie: {reference}\n"
        f"Naam: {name}\n"
        f"E-mail: {email}\n"
        f"Vlucht: {code}\n\n"
        "# interne configuratie (niet verwijderen, gebruikt door check-in-systeem)\n"
        "checkin_service=ground-ops-v3\n"
        "sync_endpoint=internal://ground-ops\n",
        encoding="utf-8",
    )


@app.post("/api/book")
def api_book():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip()
    code = str(data.get("flight", "")).strip()
    if not name or "@" not in email or not code:
        return jsonify(error="Vul naam, e-mailadres en vlucht in."), 400
    flight = rows("SELECT * FROM flights WHERE code = ?", (code,))
    if not flight:
        return jsonify(error="Onbekende vlucht."), 404
    if not flight[0]["bookable"]:
        return jsonify(error="Deze vlucht is gesloten vracht en kan niet geboekt worden."), 403
    if flight[0]["seats"] <= 0:
        return jsonify(error="Deze vlucht is vol."), 409
    reference = "IT-" + secrets.token_hex(3).upper()
    conn = db.connect()
    conn.execute("INSERT INTO bookings (reference, name, email, flight_code) VALUES (?,?,?,?)",
                 (reference, name, email, code))
    conn.execute("UPDATE flights SET seats = seats - 1 WHERE code = ?", (code,))
    conn.commit()
    conn.close()
    write_manifest(reference, name, email, code)
    return jsonify(reference=reference, flight=code)


@app.get("/api/bookings/manifest")
def api_manifest():
    name = request.args.get("file", "")
    target = (MANIFEST_DIR / name).resolve()
    if MANIFEST_DIR.resolve() not in target.parents or not target.is_file():
        abort(404)
    return Response(target.read_text(encoding="utf-8", errors="replace"), mimetype="text/plain")


# ------------------------------------------------------ dwaalspoor: crew-login

@app.post("/api/crew-login")
def api_crew_login():
    """Dwaalspoor met een zwak standaardwachtwoord (kwetsbaarheid 6), maar - net
    als /admin - ook met stringopbouw in de SQL-query, dus ook via SQL-injectie
    te omzeilen."""
    data = request.get_json(silent=True) or {}
    user = str(data.get("username", ""))
    password = str(data.get("password", ""))
    query = (
        "SELECT * FROM crew_members WHERE username = '" + user + "'"
        " AND password = '" + password + "'"
    )
    conn = db.connect()
    try:
        row = conn.execute(query).fetchone()
    except Exception:
        row = None
    finally:
        conn.close()
    if row is not None:
        session["crew"] = True
        return jsonify(ok=True)
    return jsonify(error="Onjuiste gebruikersnaam of wachtwoord."), 401


@app.get("/api/crew/bookings")
def api_crew_bookings():
    if not session.get("crew"):
        return jsonify(error="Niet ingelogd."), 401
    return jsonify(rows("SELECT reference, passenger, flight_code, status FROM old_bookings ORDER BY id"))


# ---------------------------------------------------------------- admin

def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapper


@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    """Kwetsbaarheid 2: deze pagina is zonder enige restrictie (geen interne
    netwerk-eis, geen rate limiting) publiek bereikbaar. De inloggegevens zelf
    (kwetsbaarheid 1) staan in de JS-broncode op /ops-notes (zie robots.txt). Het pad naar
    /admin zelf staat nergens vermeld - dat vinden spelers via het verborgen kristal op de
    planeet.
    De query wordt met stringopbouw gebouwd, dus ook via SQL-injectie te
    omzeilen zonder de echte inloggegevens te kennen."""
    error = None
    if request.method == "POST":
        user = request.form.get("username", "")
        password = request.form.get("password", "")
        query = (
            "SELECT * FROM administrators WHERE username = '" + user + "'"
            " AND password = '" + password + "'"
        )
        conn = db.connect()
        try:
            row = conn.execute(query).fetchone()
        except Exception:
            row = None
        finally:
            conn.close()
        if row is not None:
            session["admin"] = True
            session["admin_user"] = row["username"]
            return redirect(url_for("admin_panel"))
        error = "Onjuiste gebruikersnaam of wachtwoord."
    return render_template("admin_login.html", error=error), (401 if error else 200)


@app.get("/admin/panel")
@admin_required
def admin_panel():
    return render_template("admin_panel.html", flag=config.FLAG_ADMIN)


@app.route("/admin/database", methods=["GET", "POST"])
@admin_required
def admin_database():
    """Kwetsbaarheid 3: de toegangscode wordt met stringopbouw in de SQL-query
    geplakt, waardoor SQL-injectie de echte code omzeilt."""
    error = None
    if request.method == "POST":
        code = request.form.get("code", "")
        username = session.get("admin_user", "")
        query = (
            "SELECT * FROM db_access_codes WHERE username = '" + username + "'"
            " AND code = '" + code + "'"
        )
        conn = db.connect()
        try:
            match = conn.execute(query).fetchone()
        except Exception:
            match = None
        finally:
            conn.close()
        if match is not None:
            session["db"] = True
        else:
            error = "Toegangscode ongeldig."
    if not session.get("db"):
        return render_template("admin_gate.html", error=error)

    q = request.args.get("q", "").strip()
    if q:
        # Zoekbalk, met opzet weer stringopbouw (zelfde thema als de toegangscode
        # hierboven) - helpt zowel legitiem zoeken als een bonus SQLi-oefening.
        query = (
            "SELECT * FROM launches WHERE rocket LIKE '%" + q + "%'"
            " OR route LIKE '%" + q + "%' ORDER BY id"
        )
        conn = db.connect()
        try:
            launches = [dict(r) for r in conn.execute(query).fetchall()]
        except Exception:
            launches = []
        finally:
            conn.close()
        launch_page, launch_pages = 1, 1
    else:
        total_launches = rows("SELECT COUNT(*) AS n FROM launches")[0]["n"]
        launch_pages = max(1, -(-total_launches // LAUNCH_PAGE_SIZE))
        launch_page = min(max(request.args.get("page", 1, type=int) or 1, 1), launch_pages)
        launches = rows(
            "SELECT * FROM launches ORDER BY id LIMIT ? OFFSET ?",
            (LAUNCH_PAGE_SIZE, (launch_page - 1) * LAUNCH_PAGE_SIZE),
        )

    total_bookings = rows("SELECT COUNT(*) AS n FROM bookings")[0]["n"]
    booking_pages = max(1, -(-total_bookings // BOOKING_PAGE_SIZE))
    booking_page = min(max(request.args.get("bpage", 1, type=int) or 1, 1), booking_pages)
    bookings = rows(
        "SELECT reference, name, flight_code, created FROM bookings ORDER BY id DESC LIMIT ? OFFSET ?",
        (BOOKING_PAGE_SIZE, (booking_page - 1) * BOOKING_PAGE_SIZE),
    )

    return render_template(
        "admin_database.html",
        flag=config.FLAG_LAUNCH_ACCESS,
        launches=launches, launch_page=launch_page, launch_pages=launch_pages, q=q,
        bookings=bookings, booking_page=booking_page, booking_pages=booking_pages,
    )


@app.route("/admin/database/launch", methods=["GET", "POST"])
@admin_required
def admin_database_launch():
    """Kwetsbaarheid 4: de lanceercode is alleen als ongezouten MD5-hash
    opgeslagen (zie db.LAUNCHES) - met een online hash-cracker te kraken."""
    if not session.get("db"):
        return redirect(url_for("admin_database"))
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        if hashlib.md5(code.encode()).hexdigest() == config.LAUNCH_CODE_HASH:
            session["launched"] = True
        else:
            session["launch_error"] = "Lanceercode onjuist."
        return redirect(url_for("admin_database_launch"))
    launch = rows("SELECT * FROM launches WHERE rocket = 'IT-999 Kepra'")
    return render_template(
        "admin_launch.html",
        launch=launch[0] if launch else None,
        launched=session.get("launched", False),
        final_flag=config.FLAG_FINAL if session.get("launched") else None,
        launch_error=session.pop("launch_error", None),
    )


@app.get("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))


# ---------------------------------------------------------------- overig

@app.get("/ops-notes")
def ops_notes():
    """Kwetsbaarheid 1: interne technische notities met een debug-script dat de
    admin-inloggegevens in platte tekst bevat, per ongeluk nooit verwijderd
    voor livegang (alleen zichtbaar via "pagina-bron bekijken")."""
    return render_template(
        "ops_notes.html",
        admin_user=config.ADMIN_USER,
        admin_password=config.ADMIN_PASSWORD,
    )


@app.get("/robots.txt")
def robots():
    text = ("User-agent: *\n"
            "Disallow: /ops-notes\n"
            "Disallow: /api/crew/\n")
    return Response(text, mimetype="text/plain")


COMPRESSIBLE_SUFFIXES = (".js", ".css", ".html", ".svg", ".json")


@lru_cache(maxsize=64)
def _gzipped(path: str) -> bytes:
    with open(path, "rb") as f:
        return gzip.compress(f.read(), compresslevel=6)


@app.get("/<path:path>")
@app.get("/")
def spa(path=""):
    """Serveer de gebouwde React-site; onbekende paden vallen terug op index.html."""
    if path.startswith(("api/", "admin", "static/")):
        abort(404)
    target = DIST / path
    if path and target.is_file():
        # Vite's /assets/* bestanden hebben een hash in de naam (veilig om lang te
        # cachen); overige publieke bestanden (bv. planet.glb) een dag.
        max_age = 31536000 if path.startswith("assets/") else 86400
        # send_from_directory streamt met direct_passthrough, waardoor Flask-Compress
        # het overslaat - voor de grote JS/CSS-bundel gzippen we die zelf (eenmalig,
        # gecached), dat is op een trage VM-verbinding de grootste snelheidswinst.
        if path.endswith(COMPRESSIBLE_SUFFIXES) and "gzip" in request.headers.get("Accept-Encoding", ""):
            resp = Response(_gzipped(str(target)))
            resp.headers["Content-Type"] = mimetypes.guess_type(path)[0] or "application/octet-stream"
            resp.headers["Content-Encoding"] = "gzip"
            resp.headers["Cache-Control"] = f"public, max-age={max_age}"
            resp.headers["Vary"] = "Accept-Encoding"
            return resp
        return send_from_directory(DIST, path, max_age=max_age)
    if (DIST / "index.html").is_file():
        return send_from_directory(DIST, "index.html")
    return "Bouw de site eerst met 'npm run build' in de map website.", 503


if __name__ == "__main__":
    # threaded=True: anders verwerkt de dev-server maar 1 request tegelijk,
    # waardoor de site (meerdere JS/model-bestanden tegelijk) traag aanvoelt
    # op een VM met weinig vCPU's.
    app.run(host="0.0.0.0", port=5000, threaded=True)
