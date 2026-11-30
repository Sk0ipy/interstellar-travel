#!/usr/bin/env bash
# De target-VM: website + Flask-backend met alle 6 kwetsbaarheden (zitten in
# deze repo, zie README.md). Dit script hoeft alleen de site zelf te hosten.
#
# Draai dit vanuit de hoofdmap van de gekloonde repo op de target-VM:
#   git clone https://github.com/Sk0ipy/interstellar-travel.git
#   cd interstellar-travel
#   sudo ./vm-setup/server/setup.sh
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Draai dit script met sudo." >&2
  exit 1
fi

echo "==> Pakketten installeren"
apt-get update -y
apt-get install -y python3 python3-venv python3-pip python3-flask nodejs npm

echo "==> Website builden"
cd "${REPO_DIR}/website"
npm install
npm run build

echo "==> Backend-service (website + alle 6 kwetsbaarheden) op poort 5000"
VENV="${REPO_DIR}/backend/.venv"
python3 -m venv "${VENV}"
"${VENV}/bin/pip" install flask flask-compress

cat > /etc/systemd/system/interstellar-backend.service <<EOF
[Unit]
Description=Interstellar Travel - website + backend
After=network.target

[Service]
WorkingDirectory=${REPO_DIR}/backend
ExecStart=${VENV}/bin/python3 ${REPO_DIR}/backend/app.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now interstellar-backend.service

if [[ -n "${SUDO_USER:-}" ]]; then
  echo "==> Eigendom van node_modules/.venv teruggeven aan ${SUDO_USER}"
  chown -R "${SUDO_USER}:${SUDO_USER}" "${REPO_DIR}"
fi

echo ""
echo "Klaar."
echo "  - Website: http://<vm-ip>:5000"
