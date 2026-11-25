#!/usr/bin/env bash
set -euo pipefail
[[ "$EUID" == 0 ]] || { echo "Run on the Swarm manager using sudo"; exit 1; }
cd "$(dirname "$0")/.."
docker node ls >/dev/null
install -d -m 755 /opt/branchdesk
install -m 644 scripts/central-log-collector.py /opt/branchdesk/central-log-collector.py
mkdir -p /var/log/journal
systemd-tmpfiles --create --prefix /var/log/journal
journalctl --flush
cat > /etc/systemd/system/branchdesk-central-logs.service <<'UNIT'
[Unit]
Description=BranchDesk central Swarm log collector
After=docker.service
Requires=docker.service

[Service]
Type=simple
ExecStart=/usr/bin/python3 -u /opt/branchdesk/central-log-collector.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now branchdesk-central-logs.service
systemctl restart branchdesk-central-logs.service
echo 'Use: sudo journalctl -u branchdesk-central-logs -f'
