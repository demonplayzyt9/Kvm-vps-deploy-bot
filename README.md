# AxionHost KVM VPS Deploy Bot

Discord bot for Ubuntu 24.04 KVM guests using QEMU/libvirt. Prefix: `$`.

## Current release scope
- `$create <name> <RAM-MB> <CPU> <DISK-GB> <SSH-PUBLIC-KEY>`
- `$manage list|start|stop|reboot <name>`
- `$delete <name>` (owner only, with confirmation)
- `$node status`, `$doctor`
- Cloud-init guest initialization, SSH-key access, libvirt autostart.
- Agent API key authentication and local-only default bind.

This is a starter release, not yet a complete public multi-node billing/control plane. It deliberately does not claim provider-side inbound port forwarding is configured. The agent allocates unique SSH ports but the upstream DNAT/provider mapping must be implemented before customers can connect from the Internet. Do not expose the agent API publicly.

## Install
Upload all files to `/opt/axionhost-kvm`, then:
```bash
sudo bash install.sh
```
First run installs dependencies and downloads the Ubuntu 24.04 cloud image, then creates `.env.example` as `.env` and exits for configuration.
Edit:
```bash
nano /opt/axionhost-kvm/.env
```
Set `DISCORD_TOKEN`, `OWNER_ID`, `AGENT_API_KEY` (use `openssl rand -hex 32`), and `PUBLIC_SSH_HOST`. Then rerun:
```bash
sudo bash install.sh
```

Invite the bot with Message Content Intent enabled in the Discord Developer Portal. Keep `.env` private.

## Logs
```bash
journalctl -u axionhost-kvm-bot -f
journalctl -u axionhost-kvm-agent -f
```

## Important
- Guest SSH uses an SSH public key; password login is disabled.
- The host SSH port is not modified.
- CPU requests are capped to the host's available CPU count; RAM and disk capacity are checked before provisioning.
- Guest storage is qcow2 and must be backed up.
- The included bot uses one local node agent. Remote multi-node registration, upstream port forwarding, quotas/usage metering, billing, snapshots and AI-driven remediation are not implemented in this starter bundle.
- Review firewall and provider networking before exposing guest SSH ports.
