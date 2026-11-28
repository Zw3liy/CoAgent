# CoAgent Security Model — Alpha 1

## Trust boundaries

- The local model is not trusted to choose arbitrary operating-system commands.
- The tool registry is the only route from model output to server inspection.
- Tool names are allow-listed and tool effects are restricted to read-only.
- Service names are restricted to a fixed allow-list.
- Ollama API connections are restricted to loopback HTTP.
- Tool output is treated as untrusted data and bounded before re-entering model context.

## Explicitly unavailable

- Arbitrary shell or Python execution.
- sudo, privilege escalation or unrestricted service control.
- Docker create/start/stop/exec or mutation.
- File write, delete, upload or download tools.
- Firewall, SSH, DNS, database or package-manager changes.
- Git commit, push, pull or repository writes.
- Public HTTP API or web dashboard.

## Memory

Conversation history is stored locally in SQLite. The database directory is created with mode 0700 and the database file is set to 0600. The /clear command removes saved conversation history. No automatic cloud synchronisation is implemented. Avoid entering credentials, private keys or sensitive personal data into chat.

## Deployment controls still required

- Run as a dedicated unprivileged account.
- Do not join sudo, docker, lxd or other privileged groups.
- Keep Ollama bound to 127.0.0.1:11434.
- Do not open port 11434 in UFW or publish it through Docker or Cloudflare Tunnel.
- Establish memory retention, backup and deletion policy.
- Review all future tools and tests before release.
