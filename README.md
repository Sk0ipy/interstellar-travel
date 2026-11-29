# Interstellar Travel

Reisbureau voor raketreizen tussen planeten, gebouwd als kwetsbare machine voor een TryHackMe-room.

```
VanguardSpace/
  website/   React + three.js: de draaibare planeet en alle publieke pagina's
  backend/   Flask + SQLite: API, /admin, database, robots.txt
  *.blend    Blender-model van de planeet (planet.glb in website/public)
```

## Starten

Ontwikkelen (twee terminals):

```
cd backend
.venv\Scripts\python.exe -m flask --app app run --port 5000

cd website
npm run dev          # http://localhost:5173 (proxy naar Flask voor /api, /admin, /static)
```

Productie-achtig (alleen Flask, serveert de gebouwde site op poort 5000):

```
cd website && npm run build
cd ../backend && .venv\Scripts\python.exe app.py
```

Alle spelwaarden (inloggegevens, vlaggen) staan in `backend/config.py`.

## Kwetsbaarheden

| # | Kwetsbaarheid | OWASP / categorie | Waar op de planeet |
|---|---|---|---|
| 1 | Inloggegevens admin staan in de HTML-code | A05:2021 – Security Misconfiguration | "Over ons" (crewfoto, `img src`) |
| 2 | Adminloginpagina zonder enige restrictie publiek bereikbaar | A01:2021 – Broken Access Control | `/admin` |
| 3 | SQL-injectie op de toegangscode van de database | A03:2021 – Injection | `/admin/database` (POST) |
| 4 | Lanceercode alleen als ongezouten MD5-hash opgeslagen | A02:2021 – Cryptographic Failures | `/admin/database`, lancering IT-999 |
| 5 | Backup met admin-toegangscodes publiek in de static-map | A05:2021 – Security Misconfiguration | `/static/exports/db_codes.txt` |
| 6 | Zwak standaardwachtwoord op de dwaalspoor-login | A07:2021 – Identification and Authentication Failures | `/crew` |

Alle 6 kwetsbaarheden zitten in deze repo (website + Flask-backend) — er is geen tweede
kwetsbare VM meer nodig. `vm-setup/` bevat alleen nog het setup-script om de site zelf te
hosten; zie `vm-setup/README.md`.

> Als je een eerder gekloonde versie van deze repo al had gedraaid: verwijder
> `backend/interstellar.db` en start de backend opnieuw, zodat het nieuwe schema wordt
> aangemaakt.

## Winnend pad (minimaal 3 vlaggen)

Idee: **Admin inlog → Database → Raketlancering**.

1. **Admin inlog.** Ontdek `/admin`: via `robots.txt` (Disallow: /admin), gobuster, of de
   planeet draaien en 3x op het verborgen kristal klikken (achterzijde, nabij de zuidpool).
   De inloggegevens staan in de bestandsnaam van de crewfoto op "Over ons":
   `<gebruikersnaam>_<wachtwoord>.svg`. Inloggen geeft **vlag 1** (`FLAG_ADMIN`) op
   `/admin/panel`.
2. **Database.** Het systeemlogboek in het adminpaneel verwijst naar `/admin/database` en
   naar een nog niet opgeruimde backup. Die backup staat gewoon publiek op
   `/static/exports/db_codes.txt` en geeft de toegangscode plus **vlag 2** (`FLAG_CODES`).
   (Alternatieve route: de toegangscode-check op `/admin/database` bouwt de SQL-query met
   stringopbouw op, dus `' OR '1'='1' -- ` als code werkt ook, zonder de echte code te kennen.)
3. **Raketlancering.** In de database staat lancering IT-999 Kepra met **vlag 3**
   (`FLAG_LAUNCH_ACCESS`) en een lanceercode die alleen als MD5-hash is opgeslagen. Ontcijfer
   die hash (bv. met crackstation.net of hashcat + rockyou — het is een gewoon woord) en
   gebruik de ontcijferde code in het lanceerformulier.
4. **Laatste vlag.** Een succesvolle lancering geeft een nieuwe MD5-hash terug. Ontcijfer ook
   deze (weer een gewoon Engels woord) voor de laatste vlag: `VS{<WOORD in hoofdletters>}`.
   Gefeliciteerd!

## Dwaalspoor

`/crew` (link "Crew login" in de header): zwak standaardwachtwoord (Welkom + oprichtingsjaar), maar binnen staat alleen een alleen-lezen archief van oude boekingen. Geen vlag, geen route verder.
