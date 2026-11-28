# CoAgent Linux Deployment Plan

This document is a plan, not an installer. No server changes are made by reading it.

## Gate 0 — hardware suitability

Collect RAM, CPU, storage health and free disk space. Do not download a model before evaluating this evidence. TOS previously observed disk-sector concerns; resolve and verify storage suitability before relying on the server for persistent AI memory or critical operations.

## Gate 1 — local inference runtime

Install Ollama from its official Linux instructions. Confirm its systemd service and ensure its listener is 127.0.0.1:11434, not 0.0.0.0 or a public/Tailscale address. Confirm with ss and UFW inspection. Do not create a public proxy.

## Gate 2 — dedicated runtime identity

Create a dedicated unprivileged coagent identity only after approved change control. It must not be in sudo, docker, lxd or other privileged groups. Install the package under /opt/tos/coagent in a dedicated virtual environment; configuration under /etc/tos-coagent; data under /var/lib/tos-coagent; logs under /var/log/tos-coagent.

Set strict directory and file permissions. Review whether the chosen memory location has an appropriate backup and retention policy.

## Gate 3 — first run

Run python3 -m coagent --doctor, inspect available model names, then start the interactive CLI under the dedicated account. Test each read-only tool individually. Confirm attempts to invoke unknown tools or write actions are rejected.

## Gate 4 — future background operation

Do not install a permanent daemon, web interface or scheduler in alpha 1. First complete tests, memory policy, log redaction, model resource tuning and service isolation. A future scheduled monitor should use a systemd timer and one-shot read-only checks rather than expose an inbound port.
