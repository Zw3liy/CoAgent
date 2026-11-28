"""Configuration loading and safety validation for CoAgent."""

from __future__ import annotations

import ipaddress
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


class ConfigError(ValueError):
    pass


def _is_loopback_url(value: str) -> bool:
    parsed = urlparse(value)
    if (
        parsed.scheme != "http"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        return False
    host = parsed.hostname.lower()
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


@dataclass(frozen=True)
class Config:
    model: str = "qwen3:4b"
    ollama_url: str = "http://127.0.0.1:11434"
    request_timeout: int = 180
    max_tool_rounds: int = 4
    history_messages: int = 16
    memory_enabled: bool = True
    memory_path: Path = Path.home() / ".local/share/tos-coagent/memory.sqlite3"

    @classmethod
    def load(cls, path: Path | None = None) -> "Config":
        config_path = path or default_config_path()
        raw: dict = {}
        if config_path.exists():
            try:
                with config_path.open("rb") as stream:
                    raw = tomllib.load(stream)
            except (OSError, tomllib.TOMLDecodeError) as exc:
                raise ConfigError(f"Cannot read configuration {config_path}: {exc}") from exc

        agent = raw.get("agent", {})
        ollama = raw.get("ollama", {})
        memory = raw.get("memory", {})
        base_url = os.environ.get("COAGENT_OLLAMA_URL", ollama.get("base_url", cls.ollama_url))
        model = os.environ.get("COAGENT_MODEL", ollama.get("model", cls.model))
        memory_path = Path(memory.get("path", str(cls.memory_path))).expanduser()

        if not _is_loopback_url(base_url):
            raise ConfigError(
                "Ollama must use local loopback HTTP only (127.0.0.1, ::1 or localhost). "
                "Remote model endpoints are disabled in this build."
            )
        if not isinstance(model, str) or not model.strip() or len(model) > 160:
            raise ConfigError("ollama.model must be a non-empty model name.")

        timeout = int(ollama.get("request_timeout", 180))
        rounds = int(agent.get("max_tool_rounds", 4))
        history = int(agent.get("history_messages", 16))
        if not 10 <= timeout <= 900:
            raise ConfigError("ollama.request_timeout must be between 10 and 900 seconds.")
        if not 1 <= rounds <= 8:
            raise ConfigError("agent.max_tool_rounds must be between 1 and 8.")
        if not 0 <= history <= 40:
            raise ConfigError("agent.history_messages must be between 0 and 40.")

        return cls(
            model=model.strip(),
            ollama_url=base_url.rstrip("/"),
            request_timeout=timeout,
            max_tool_rounds=rounds,
            history_messages=history,
            memory_enabled=bool(memory.get("enabled", True)),
            memory_path=memory_path,
        )


def default_config_path() -> Path:
    override = os.environ.get("COAGENT_CONFIG")
    if override:
        return Path(override).expanduser()
    system_path = Path("/etc/tos-coagent/config.toml")
    if system_path.exists():
        return system_path
    return Path.home() / ".config/tos-coagent/config.toml"
