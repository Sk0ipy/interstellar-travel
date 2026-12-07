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
| 1 | Admininloggegevens staan in platte tekst in een debug-script in de pagina-bron | A05:2021 – Security Misconfiguration | `/ops-notes` (via `robots.txt`) |
| 2 | Adminloginpagina zonder enige restrictie publiek bereikbaar, en zelf ook SQL-injecteerbaar | A01:2021 – Broken Access Control | `/admin` |
| 3 | SQL-injectie op de toegangscode van de database | A03:2021 – Injection | `/admin/database` (POST) |
| 4 | Lanceercode alleen als ongezouten MD5-hash opgeslagen | A02:2021 – Cryptographic Failures | `/admin/database`, lancering IT-999 |
| 5 | Zwak standaardwachtwoord op de dwaalspoor-login, zelf ook SQL-injecteerbaar | A07:2021 – Identification and Authentication Failures | `/crew` |

Alle kwetsbaarheden zitten in deze repo (website + Flask-backend) — er is geen tweede
kwetsbare VM meer nodig. `vm-setup/` bevat alleen nog het setup-script om de site zelf te
hosten; zie `vm-setup/README.md`.

> Als je een eerder gekloonde versie van deze repo al had gedraaid: verwijder
> `backend/interstellar.db` en start de backend opnieuw, zodat het nieuwe schema wordt
> aangemaakt.

## Winnend pad (minimaal 3 vlaggen)

Idee: **Admin inlog → Database → Raketlancering**.

1. **Admin inlog.** `robots.txt` verwijst naar `/ops-notes`. Bekijk de paginabron
   ("pagina-bron bekijken" / Ctrl+U) van die pagina: in een `<script>`-blokje staat een
   vergeten debug-login met de admin-inloggegevens in platte tekst. Het pad `/admin` zelf
   staat nergens vermeld - dat vind je via de planeet draaien en 3x op het verborgen
   kristal klikken (achterzijde, nabij de zuidpool). Inloggen geeft **vlag 1**
   (`FLAG_ADMIN`) op `/admin/panel`.
   (Alternatieve route: `/admin` bouwt de inlogquery ook met stringopbouw op, dus
   `' OR '1'='1' -- ` als gebruikersnaam/wachtwoord werkt ook, zonder de echte inloggegevens
   te kennen.)
2. **Database.** De toegangscode-check op `/admin/database` bouwt de SQL-query met
   stringopbouw op, dus `' OR '1'='1' -- ` als code geeft toegang zonder de echte code te
   kennen.
3. **Raketlancering.** In de database staat lancering IT-999 Kepra met **vlag 2**
   (`FLAG_LAUNCH_ACCESS`) en een lanceercode die alleen als MD5-hash is opgeslagen. Ontcijfer
   die hash (bv. met crackstation.net of hashcat + rockyou — het is een gewoon woord) en
   gebruik de ontcijferde code in het lanceerformulier.
4. **Laatste vlag.** Een succesvolle lancering toont direct de laatste vlag (`VS{IGNITION}`).
   Gefeliciteerd!

## Dwaalspoor

`/crew` (link "Crew login" in de header): zwak standaardwachtwoord (Welkom + oprichtingsjaar),
ook via SQL-injectie (`' OR '1'='1' -- `) te omzeilen, maar binnen staat alleen een
alleen-lezen archief van oude boekingen. Geen vlag, geen route verder.
