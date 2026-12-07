"""Instellingen voor de Interstellar Travel-machine.

Alles in dit bestand zijn spelwaarden voor de TryHackMe-room (geen echte geheimen).
Pas ze hier aan; de rest van de code leest ze vanuit dit bestand.
"""
import hashlib

# Admin-account. De inloggegevens staan in een debug-script in de JS-broncode
# van /ops-notes (kwetsbaarheid 1), een pagina die via robots.txt te vinden is.
# Het pad /admin zelf staat nergens vermeld - spelers vinden dat zelf (via het
# verborgen kristal op de planeet).
ADMIN_USER = "fleetadmin"
ADMIN_PASSWORD = "Orbit-Kepra-2026"

# Dwaalspoor: crew-login met een zwak standaardwachtwoord, maar ook (net als
# /admin) met stringopbouw in de SQL-query - dus met SQL-injectie te omzeilen.
CREW_USER = "crew"
CREW_PASSWORD = "Welkom2024"

# Echte toegangscode voor /admin/database; bedoeld om via SQL-injectie
# omzeild te worden (zie kwetsbaarheid 3).
DB_ACCESS_CODE = "KEPRA-7F3A"

# Kwetsbaarheid 4: de lanceercode wordt opgeslagen als ongezouten MD5-hash
# (cryptographic failure). Het is een veelvoorkomend woord, dus met een
# online hash-cracker (bv. crackstation.net) te achterhalen.
LAUNCH_CODE = "launchcode"
LAUNCH_CODE_HASH = hashlib.md5(LAUNCH_CODE.encode()).hexdigest()

# Vlaggen
FLAG_ADMIN = "VS{ADMIN_PANEL_ACCESS}"                  # /admin/panel, na inloggen
FLAG_LAUNCH_ACCESS = "VS{LAUNCH_SEQUENCE_UNLOCKED}"    # in /admin/database, bij de lanceercode
FLAG_FINAL = "VS{IGNITION}"                            # direct zichtbaar na een succesvolle lancering

SECRET_KEY = "interstellar-travel-dev-key-change-me"
