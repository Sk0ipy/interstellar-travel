"""Instellingen voor de Interstellar Travel-machine.

Alles in dit bestand zijn spelwaarden voor de TryHackMe-room (geen echte geheimen).
Pas ze hier aan; de rest van de code leest ze vanuit dit bestand.
"""
import hashlib

# Admin-account. De inloggegevens zitten in de bestandsnaam van de crewfoto op
# de pagina "Over ons": <gebruikersnaam>_<wachtwoord>.svg (kwetsbaarheid 1).
ADMIN_USER = "fleetadmin"
ADMIN_PASSWORD = "Orbit-Kepra-2026"
ADMIN_IMAGE_NAME = f"{ADMIN_USER}_{ADMIN_PASSWORD}.svg"

# Dwaalspoor: crew-login met een zwak standaardwachtwoord (kwetsbaarheid 6),
# zonder nuttige data achter de login.
CREW_USER = "crew"
CREW_PASSWORD = "Welkom2024"

# Kwetsbaarheid 5: de toegangscode voor /admin/database staat gewoon in een
# onbeveiligd, publiek bestand (security misconfiguration) in plaats van
# alleen zichtbaar te zijn voor de ingelogde admin.
DB_ACCESS_CODE = "KEPRA-7F3A"

# Kwetsbaarheid 4: de lanceercode wordt opgeslagen als ongezouten MD5-hash
# (cryptographic failure). Het is een veelvoorkomend woord, dus met een
# online hash-cracker (bv. crackstation.net) te achterhalen.
LAUNCH_CODE = "launchcode"
LAUNCH_CODE_HASH = hashlib.md5(LAUNCH_CODE.encode()).hexdigest()

# Laatste puzzel: na een succesvolle lancering krijgt de speler nog een
# MD5-hash. Ontcijferen geeft het woord dat de laatste vlag vormt.
FINAL_WORD = "ignition"
FINAL_WORD_HASH = hashlib.md5(FINAL_WORD.encode()).hexdigest()

# Vlaggen
FLAG_ADMIN = "VS{ADMIN_PANEL_ACCESS}"                  # /admin/panel, na inloggen
FLAG_CODES = "VS{DB_CODE_LEAKED}"                      # publiek db_codes.txt-bestand
FLAG_LAUNCH_ACCESS = "VS{LAUNCH_SEQUENCE_UNLOCKED}"    # in /admin/database, bij de lanceercode
FLAG_FINAL = "VS{" + FINAL_WORD.upper() + "}"          # na het ontcijferen van de laatste MD5-hash

SECRET_KEY = "interstellar-travel-dev-key-change-me"
