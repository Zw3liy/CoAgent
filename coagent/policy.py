"""Tool policy: this release registers read-only tools only."""

from __future__ import annotations


class PolicyError(PermissionError):
    pass


class ToolPolicy:
    ALLOWED_EFFECT = "read_only"

    @staticmethod
    def check(tool_name: str, effect: str, allowed_names: set[str]) -> None:
        if tool_name not in allowed_names:
            raise PolicyError(f"Tool '{tool_name}' is not registered or allowed.")
        if effect != ToolPolicy.ALLOWED_EFFECT:
            raise PolicyError(
                f"Tool '{tool_name}' has effect '{effect}'. This release permits read-only tools only."
            )
