"""Interactive terminal interface for CoAgent."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .agent import CoAgent
from .config import Config, ConfigError, default_config_path
from .memory import MemoryStore
from .ollama_client import OllamaClient, OllamaError
from .tools import ToolRegistry, server_overview

BANNER = """
============================================================
  TOS CoAgent Local AI  |  Linux Server Assistant
============================================================
  Local model - Local memory - Read-only server tools
============================================================
"""


def doctor(config: Config, client: OllamaClient) -> int:
    print("CoAgent doctor")
    print(f"Version: {__version__}")
    print(f"Config: {default_config_path()}")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Model configured: {config.model}")
    try:
        models = client.models()
        print("Ollama API: reachable on loopback")
        print("Installed models:")
        if not models:
            print("  (none)")
        for model in models:
            print(f"  - {model}")
        if config.model not in models:
            print("WARNING: configured model is not installed. No model will be downloaded automatically.")
            return 2
        print("Model: available")
        return 0
    except OllamaError as exc:
        print(f"Ollama API: NOT READY ({exc})")
        return 2


def main() -> int:
    parser = argparse.ArgumentParser(description="TOS CoAgent local Linux AI assistant")
    parser.add_argument("--config", help="Path to TOML configuration")
    parser.add_argument("--doctor", action="store_true", help="Check local Ollama and model readiness")
    parser.add_argument("--no-memory", action="store_true", help="Do not load or save conversation history")
    parser.add_argument("--version", action="version", version=f"CoAgent {__version__}")
    args = parser.parse_args()

    try:
        config = Config.load(path=Path(args.config).expanduser() if args.config else None)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    client = OllamaClient(config.ollama_url, config.request_timeout)
    if args.doctor:
        return doctor(config, client)

    registry = ToolRegistry()
    memory = None
    if config.memory_enabled and not args.no_memory:
        try:
            memory = MemoryStore(config.memory_path)
        except OSError as exc:
            print(f"Memory unavailable; continuing without persistence: {exc}", file=sys.stderr)

    print(BANNER)
    print(f"Model: {config.model}")
    print(f"Memory: {'enabled' if memory else 'disabled'}")
    print("Type /help for commands. This build is read-only.\n")

    agent = CoAgent(config, client, registry, memory)
    while True:
        try:
            text = input("You > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nCoAgent closed.")
            return 0
        if not text:
            continue
        command = text.lower()
        if command in {"/exit", "/quit"}:
            print("CoAgent closed.")
            return 0
        if command == "/help":
            print("Commands: /help, /status, /models, /clear, /exit")
            continue
        if command == "/status":
            print(json.dumps(server_overview({}), indent=2))
            continue
        if command == "/models":
            try:
                print("\n".join(client.models()) or "No local models installed.")
            except OllamaError as exc:
                print(f"Ollama error: {exc}")
            continue
        if command == "/clear":
            if memory:
                memory.clear()
            print("Local conversation history cleared.")
            continue
        try:
            answer = agent.reply(text)
            print(f"\nCoAgent > {answer}\n")
        except OllamaError as exc:
            print(f"\nCoAgent error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
