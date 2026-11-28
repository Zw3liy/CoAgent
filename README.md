# TOS CoAgent — Local AI server assistant

CoAgent is being developed into the local AI brain for TOS server operations. The repository contains a legacy Windows prototype and a new Linux-local AI core under active development.

## Linux-local core (alpha 1)

- Interactive natural-language terminal chat.
- Local Ollama inference through loopback HTTP only.
- Local SQLite conversation history with a clear command.
- Read-only Linux tools for server overview, systemd service status, listeners, Docker container listing and block-device layout.
- Fixed tool allow-list, bounded tool-call loop and no arbitrary shell command tool.
- No write operations, privilege escalation, GitHub pushes or automatic repair in alpha 1.

## Run

Python 3.11+ is required. Ollama must be installed locally and the selected model must already be present.

Run: python3 -m coagent --doctor
Then: python3 -m coagent

Copy config.example.toml to ~/.config/tos-coagent/config.toml and select a locally installed model that supports tool calling.

## Security

Do not run legacy scripts/co_check_agent.bat on a server: it can terminate processes by port match and restart Apache/MySQL. Do not run co_upgrade.py on a production checkout: it overwrites module files. Legacy code is retained but is not used by the Linux package.

Ollama must remain bound to 127.0.0.1:11434; do not expose that port through UFW, Docker or Cloudflare Tunnel. Run CoAgent under a dedicated unprivileged account with no sudo, Docker or LXD group membership.

See docs/SECURITY_MODEL.md and docs/DEPLOYMENT_PLAN.md.

## Tests

Run: python3 -m unittest discover -s tests -v

This alpha release is not a production autonomous administrator. Model selection and installation must wait until the server's available RAM, CPU and storage health have been measured.


## Server preflight

Before installing Ollama or downloading a model on the TOS server, run the read-only hardware/runtime check:

```bash
bash scripts/coagent_preflight.sh
```

For SMART attributes, run it with sudo if smartctl is already installed:

```bash
sudo bash scripts/coagent_preflight.sh
```

This script does not install packages, download models, change services, write to disks or alter the firewall.
