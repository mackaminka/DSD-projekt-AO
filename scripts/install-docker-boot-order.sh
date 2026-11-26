#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run with sudo on each VM"; exit 1; }
systemctl enable tailscaled containerd docker
mkdir -p /etc/systemd/system/docker.service.d
file=/etc/systemd/system/docker.service.d/tailscale.conf
if [[ -f "$file" ]]; then cp -a "$file" "$file.before-062"; fi
cat > "$file" <<'EOF'
[Unit]
Wants=network-online.target tailscaled.service
After=network-online.target tailscaled.service
[Service]
ExecStartPre=
ExecStartPre=/usr/bin/timeout 120 /bin/sh -c 'until ip -4 addr show dev tailscale0 scope global 2>/dev/null | grep -q "inet "; do sleep 2; done'
EOF
systemctl daemon-reload
systemctl cat docker --no-pager
echo "Installed; Docker was NOT restarted. Verify on next controlled reboot."
