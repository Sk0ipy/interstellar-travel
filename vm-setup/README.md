# VM-opzet

Alle 6 kwetsbaarheden zitten in de website + Flask-backend zelf (zie de hoofd-`README.md`).
Je hebt dus maar één VM nodig, en die heeft geen speciale aanvaller-tooling nodig — een
gewone browser (en eventueel `gobuster`/curl voor het vinden van `/static/exports/...`) is
genoeg om de room te spelen.

## Target-VM opzetten

Ubuntu Server 22.04 LTS. Netwerk is vrij te kiezen (NAT met portforwarding, Intern netwerk +
host-only, bridged, etc.) zolang je browser bij `http://<vm-ip>:5000` kan komen.

```bash
sudo apt update && sudo apt install -y git
git clone https://github.com/Sk0ipy/interstellar-travel.git
cd interstellar-travel
sudo ./vm-setup/server/setup.sh
```

Dit script builat de website en start de Flask-backend als systemd-service op **poort 5000**.
Het script is idempotent: opnieuw draaien overschrijft alleen zijn eigen configuratie.

Als je een eerdere versie van deze room al had gedraaid (met de oude kwetsbaarheden 3-6 op
poort 8080): die zijn vervallen. Verwijder gerust `backend/interstellar.db` na het updaten
zodat het nieuwe databaseschema wordt aangemaakt, en verwijder handmatig eventuele oude
`controlepaneel.service`/cron-regels als je die nog had draaien:

```bash
sudo systemctl disable --now controlepaneel.service 2>/dev/null || true
sudo rm -f /etc/systemd/system/controlepaneel.service
(crontab -l 2>/dev/null | grep -v run_maintenance.sh) | crontab -
```

Zie de hoofd-`README.md` voor de kwetsbaarhedentabel en het winnend pad.
