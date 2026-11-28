"""Allow-listed, read-only Linux inspection tools for CoAgent."""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable

from .policy import PolicyError, ToolPolicy


SERVICE_ALLOWLIST = {
    "named.service", "tailscaled.service", "docker.service", "containerd.service",
    "ssh.service", "ssh.socket", "fail2ban.service", "crowdsec.service",
    "cloudflared.service", "nginx.service", "postgresql.service",
    "systemd-resolved.service",
}


def _run(argv: list[str], timeout: int = 8, limit: int = 12000) -> dict[str, Any]:
    try:
        completed = subprocess.run(
            argv, capture_output=True, text=True, timeout=timeout, check=False,
            env={**os.environ, "LC_ALL": "C"},
        )
        return {
            "returncode": completed.returncode,
            "stdout": completed.stdout[:limit],
            "stderr": completed.stderr[:2000],
        }
    except FileNotFoundError:
        return {"error": f"Required executable not found: {argv[0]}"}
    except subprocess.TimeoutExpired:
        return {"error": f"Command timed out after {timeout} seconds: {argv[0]}"}
    except OSError as exc:
        return {"error": f"Could not execute {argv[0]}: {exc}"}


def server_overview(_: dict[str, Any]) -> dict[str, Any]:
    memory: dict[str, int] = {}
    try:
        for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
            key, _, value = line.partition(":")
            if key in {"MemTotal", "MemAvailable", "SwapTotal", "SwapFree"}:
                memory[key] = int(value.strip().split()[0]) * 1024
    except (OSError, ValueError, IndexError):
        pass

    uptime_seconds = None
    try:
        uptime_seconds = round(float(Path("/proc/uptime").read_text().split()[0]))
    except (OSError, ValueError, IndexError):
        pass

    os_release: dict[str, str] = {}
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            key, separator, value = line.partition("=")
            if separator and key in {"PRETTY_NAME", "VERSION_ID", "ID"}:
                os_release[key] = value.strip().strip('"')
    except OSError:
        pass

    disks: dict[str, dict[str, int]] = {}
    for mount in ("/", "/srv/tos-data", "/srv/backups"):
        path = Path(mount)
        if path.exists():
            try:
                usage = shutil.disk_usage(path)
                disks[mount] = {
                    "total_bytes": usage.total,
                    "used_bytes": usage.used,
                    "free_bytes": usage.free,
                }
            except OSError:
                continue

    try:
        load = list(os.getloadavg())
    except (AttributeError, OSError):
        load = []

    return {
        "hostname": platform.node(),
        "os": os_release,
        "kernel": platform.release(),
        "architecture": platform.machine(),
        "cpu_logical_count": os.cpu_count(),
        "load_average_1_5_15": load,
        "uptime_seconds": uptime_seconds,
        "memory_bytes": memory,
        "disk_usage": disks,
        "read_only": True,
    }


def service_status(arguments: dict[str, Any]) -> dict[str, Any]:
    unit = arguments.get("unit")
    if unit not in SERVICE_ALLOWLIST:
        raise PolicyError("Requested unit is not on the CoAgent service allow-list.")
    result = _run([
        "systemctl", "show", unit,
        "--property=LoadState,ActiveState,SubState,UnitFileState",
        "--no-pager",
    ])
    properties: dict[str, str] = {}
    for line in result.get("stdout", "").splitlines():
        key, separator, value = line.partition("=")
        if separator:
            properties[key] = value
    return {"unit": unit, "properties": properties, "command": result, "read_only": True}


def listening_ports(_: dict[str, Any]) -> dict[str, Any]:
    result = _run(["ss", "-H", "-lntup"], timeout=8, limit=16000)
    lines = result.get("stdout", "").splitlines()
    return {
        "listeners": lines[:100],
        "line_count": len(lines),
        "truncated": len(lines) > 100,
        "stderr": result.get("stderr", ""),
        "read_only": True,
    }


def docker_status(_: dict[str, Any]) -> dict[str, Any]:
    result = _run([
        "docker", "ps", "--no-trunc",
        "--format", "{{.Names}}\\t{{.Image}}\\t{{.Status}}\\t{{.Ports}}",
    ], timeout=10, limit=12000)
    if result.get("returncode") not in (0, None):
        result["note"] = "Docker inspection failed. CoAgent will not request docker-group or root access."
    return {"containers": result, "read_only": True}


def disk_layout(_: dict[str, Any]) -> dict[str, Any]:
    result = _run([
        "lsblk", "-J", "-e7", "-o",
        "NAME,TYPE,SIZE,FSTYPE,FSVER,MOUNTPOINTS,PKNAME",
    ], timeout=10, limit=18000)
    parsed: Any = None
    if result.get("returncode") == 0:
        try:
            parsed = json.loads(result.get("stdout", ""))
        except json.JSONDecodeError:
            parsed = None
    return {"layout": parsed, "command": result, "read_only": True}


class ToolRegistry:
    def __init__(self) -> None:
        self._functions: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
            "server_overview": server_overview,
            "service_status": service_status,
            "listening_ports": listening_ports,
            "docker_status": docker_status,
            "disk_layout": disk_layout,
        }
        self._schemas = [
            {"type": "function", "function": {"name": "server_overview", "description": "Read Linux OS, kernel, CPU, load, uptime, RAM and mount capacity. Read-only.", "parameters": {"type": "object", "properties": {}, "required": []}}},
            {"type": "function", "function": {"name": "service_status", "description": "Read the state of one allow-listed systemd service. Does not modify it.", "parameters": {"type": "object", "properties": {"unit": {"type": "string", "enum": sorted(SERVICE_ALLOWLIST)}}, "required": ["unit"]}}},
            {"type": "function", "function": {"name": "listening_ports", "description": "List listening TCP and UDP sockets using ss. Read-only.", "parameters": {"type": "object", "properties": {}, "required": []}}},
            {"type": "function", "function": {"name": "docker_status", "description": "List running Docker containers. Read-only; fails safely without Docker socket permission.", "parameters": {"type": "object", "properties": {}, "required": []}}},
            {"type": "function", "function": {"name": "disk_layout", "description": "Read block-device layout and mounts using lsblk. Read-only.", "parameters": {"type": "object", "properties": {}, "required": []}}},
        ]

    @property
    def schemas(self) -> list[dict[str, Any]]:
        return self._schemas

    @property
    def names(self) -> set[str]:
        return set(self._functions)

    def execute(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        ToolPolicy.check(name, "read_only", self.names)
        if not isinstance(arguments, dict):
            raise PolicyError("Tool arguments must be a JSON object.")
        return self._functions[name](arguments)
