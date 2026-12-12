# AxionHost VPS Management Bot

A self-hosted Discord VPS management bot with LXC/LXD and KVM/libvirt provisioning paths, SSH/SSHX and tunnel-related tooling, node management, VPS lifecycle commands, monitoring and reward-management code.

> **Important architecture note:** This release is the supplied AxionHost LXC/KVM codebase. It is **not a Docker-only VPS bot**. LXC/LXD features require a working LXD/Incus host; KVM features require `/dev/kvm` and working libvirt. The installer attempts to install the host dependencies, but cannot make unavailable provider virtualization features work.

## Files

- `bot.py` — Discord bot source.
- `install.sh` — Ubuntu/Debian-oriented installer/updater. Backs up the current bot and `.env`, installs dependencies, creates a Python virtual environment and configures `bot.service`.
- `requirements.txt` — Python dependencies.
- `.gitignore` — prevents secrets, local state and generated files from being committed.

## Requirements

- Ubuntu 24.04 recommended (Ubuntu/Debian host with systemd and APT).
- Root access (`sudo`).
- A Discord application/bot and its token.
- Outbound network access to Discord and package repositories.
- LXC/LXD/Incus support for container VPSs.
- `/dev/kvm`, CPU virtualization exposure and libvirt for KVM VPSs. If the provider does not expose `/dev/kvm`, KVM deployment will not work.
- SSH/SSHX and tunnel services depend on outbound connectivity and provider/network policy. A successful install or Python syntax check does not prove remote tunnel connectivity.

## Install from GitHub

Replace `YOUR_GITHUB_REPOSITORY` with the repository URL after uploading these files:

```bash
sudo apt-get update
sudo apt-get install -y git
 git clone YOUR_GITHUB_REPOSITORY
cd YOUR_REPOSITORY_FOLDER
sudo bash install.sh
```

The installer asks for:

1. Discord bot token (input is hidden).
2. Main admin Discord user ID.
3. Discord guild/server ID (defaults to the configured AxionHost guild).
4. Command prefix (defaults to `$`).
5. Bot display name and developer label.

It writes the runtime configuration to `/root/.env` with restrictive permissions. **Never commit `/root/.env` or share your bot token.**

## Service management

```bash
systemctl status bot --no-pager -l
journalctl -u bot -n 100 --no-pager
journalctl -u bot -f
systemctl restart bot
systemctl stop bot
systemctl start bot
```

## New VPS first-boot package setup

After a VPS is created, the bot schedules a guest-side setup task after a 10-second delay. For Ubuntu/Debian guests it runs:

```bash
apt-get update -y
apt-get upgrade -y
apt-get install -y --no-install-recommends curl neofetch ca-certificates
```

This runs inside the newly created guest, not on the host. The deployment is not rolled back if the package bootstrap fails; the bot records the bootstrap result in the VPS record/logs. The guest needs working DNS and outbound access to Ubuntu/Debian package mirrors. APT upgrades may take several minutes and can fail on locked/broken package databases or unavailable mirrors.

## Security and operations

- Keep `.env` private and mode `600`; never upload it to GitHub.
- Do not expose SSHX/tunnel credentials or customer VPS passwords in public logs.
- Restrict bot permissions and admin commands to trusted users/channels.
- Keep host and guest images updated; take backups before upgrades.
- Do not assume SSH, SSHX, Pinggy or Cloudflare Tunnel is working merely because the bot service is online. Test each connection path on a disposable VPS before serving customers.
- Review provider terms before offering nested virtualization or public tunneling.

## Validation

The packaged source was checked with Python `py_compile`, the installer with `bash -n`, and a static AST scan of Discord command names/aliases. These are static checks only. They do **not** constitute a live deployment test and do not confirm Discord gateway access, actual LXC/KVM provisioning, SSH login, SSHX web sessions, or tunnel reconnection on your VPS.
