import unittest

from coagent.policy import PolicyError, ToolPolicy
from coagent.tools import SERVICE_ALLOWLIST, ToolRegistry


class ToolPolicyTests(unittest.TestCase):
    def test_registered_read_only_tool_allowed(self):
        ToolPolicy.check("server_overview", "read_only", {"server_overview"})

    def test_unknown_tool_rejected(self):
        with self.assertRaises(PolicyError):
            ToolPolicy.check("run_shell", "read_only", {"server_overview"})

    def test_write_effect_rejected(self):
        with self.assertRaises(PolicyError):
            ToolPolicy.check("restart_service", "write", {"restart_service"})

    def test_service_allowlist_excludes_arbitrary_units(self):
        self.assertIn("named.service", SERVICE_ALLOWLIST)
        self.assertNotIn("attacker-controlled.service", SERVICE_ALLOWLIST)

    def test_registry_rejects_unknown_tool(self):
        registry = ToolRegistry()
        with self.assertRaises(PolicyError):
            registry.execute("run_shell", {"command": "id"})


if __name__ == "__main__":
    unittest.main()
