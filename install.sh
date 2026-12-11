#!/usr/bin/env bash
set -euo pipefail
if [[ $EUID -ne 0 ]]; then echo "Run as root: sudo bash install.sh"; exit 1; fi
ROOT=/opt/axionhost-kvm
DATA=/var/lib/axionhost-kvm
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y python3 python3-venv python3-pip qemu-kvm libvirt-daemon-system libvirt-clients virtinst qemu-utils cloud-image-utils genisoimage curl ca-certificates
systemctl enable --now libvirtd
mkdir -p "$ROOT" "$ROOT/data" "$DATA/images" "$DATA/cloud-init" /var/lib/libvirt/images
if ! virsh net-info default >/dev/null 2>&1; then
  virsh net-define /usr/share/libvirt/networks/default.xml
fi
virsh net-autostart default || true
virsh net-start default 2>/dev/null || true
if [[ ! -f /var/lib/libvirt/images/ubuntu-24.04-server-cloudimg-amd64.img ]]; then
  curl -fL --retry 3 https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img -o /var/lib/libvirt/images/ubuntu-24.04-server-cloudimg-amd64.img
fi
python3 -m venv "$ROOT/venv"
"$ROOT/venv/bin/pip" install --upgrade pip
"$ROOT/venv/bin/pip" install -r "$ROOT/requirements.txt"
if [[ ! -f "$ROOT/.env" ]]; then
  cp "$ROOT/.env.example" "$ROOT/.env"
  echo
  echo "Edit $ROOT/.env and set DISCORD_TOKEN, OWNER_ID, AGENT_API_KEY and PUBLIC_SSH_HOST."
  echo "Generate key: openssl rand -hex 32"
  exit 0
fi
chmod 600 "$ROOT/.env"
cat >/etc/systemd/system/axionhost-kvm-agent.service <<EOF
[Unit]
Description=AxionHost KVM Node Agent
After=network-online.target libvirtd.service
Wants=network-online.target
[Service]
Type=simple
WorkingDirectory=$ROOT
EnvironmentFile=$ROOT/.env
Environment=DATA_DIR=$DATA
Environment=BASE_IMAGE=/var/lib/libvirt/images/ubuntu-24.04-server-cloudimg-amd64.img
ExecStart=$ROOT/venv/bin/uvicorn agent:app --host \${AGENT_BIND:-127.0.0.1} --port \${AGENT_PORT:-8765}
Restart=always
RestartSec=5
User=root
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
ReadWritePaths=$DATA /var/lib/libvirt/images
[Install]
WantedBy=multi-user.target
EOF
cat >/etc/systemd/system/axionhost-kvm-bot.service <<EOF
[Unit]
Description=AxionHost KVM Discord Bot
After=network-online.target axionhost-kvm-agent.service
Wants=network-online.target
[Service]
Type=simple
WorkingDirectory=$ROOT
EnvironmentFile=$ROOT/.env
ExecStart=$ROOT/venv/bin/python $ROOT/bot.py
Restart=always
RestartSec=5
User=root
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now axionhost-kvm-agent axionhost-kvm-bot
systemctl status axionhost-kvm-agent --no-pager || true
systemctl status axionhost-kvm-bot --no-pager || true
echo "Installed. Logs: journalctl -u axionhost-kvm-bot -f"
