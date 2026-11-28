import unittest

from coagent.agent import (
    MAX_TOOL_ARGUMENT_BYTES,
    MAX_TOOL_CALLS_PER_REPLY,
    MAX_TOOL_CALLS_PER_RESPONSE,
    CoAgent,
)
from coagent.config import Config


class FakeClient:
    def __init__(self, responses):
        self.responses = list(responses)

    def chat(self, model, messages, tools):
        if not self.responses:
            raise AssertionError("Unexpected extra model request")
        return self.responses.pop(0)


class FakeRegistry:
    schemas = []

    def __init__(self):
        self.calls = []

    def execute(self, name, arguments):
        self.calls.append((name, arguments))
        return {"read_only": True, "tool": name}


def tool_call(arguments=None, name="server_overview"):
    return {
        "function": {
            "name": name,
            "arguments": {} if arguments is None else arguments,
        }
    }


class AgentSafetyTests(unittest.TestCase):
    def make_agent(self, responses):
        client = FakeClient(responses)
        registry = FakeRegistry()
        agent = CoAgent(Config(), client, registry, None)
        return agent, registry

    def test_single_response_tool_call_limit_is_enforced_before_execution(self):
        calls = [tool_call() for _ in range(MAX_TOOL_CALLS_PER_RESPONSE + 1)]
        agent, registry = self.make_agent([{"tool_calls": calls}])

        answer = agent.reply("Inspect the server")

        self.assertIn("stopped safely", answer)
        self.assertEqual(registry.calls, [])

    def test_total_tool_call_limit_is_enforced_across_rounds(self):
        first = {"tool_calls": [tool_call() for _ in range(4)]}
        second = {"tool_calls": [tool_call() for _ in range(4)]}
        third = {"tool_calls": [tool_call()]}
        agent, registry = self.make_agent([first, second, third])

        answer = agent.reply("Inspect everything")

        self.assertIn("per-reply limit", answer)
        self.assertEqual(len(registry.calls), MAX_TOOL_CALLS_PER_REPLY)

    def test_oversized_json_arguments_are_rejected(self):
        oversized = '{"value":"' + ("x" * MAX_TOOL_ARGUMENT_BYTES) + '"}'
        agent, registry = self.make_agent([
            {"tool_calls": [tool_call(oversized)]},
            {"content": "The oversized request was rejected."},
        ])

        answer = agent.reply("Run the diagnostic")

        self.assertEqual(registry.calls, [])
        self.assertEqual(answer, "The oversized request was rejected.")

    def test_non_object_arguments_are_rejected(self):
        agent, registry = self.make_agent([
            {"tool_calls": [tool_call(["not", "an", "object"])]},
            {"content": "The malformed arguments were rejected."},
        ])

        answer = agent.reply("Run the diagnostic")

        self.assertEqual(registry.calls, [])
        self.assertEqual(answer, "The malformed arguments were rejected.")

    def test_invalid_tool_call_container_is_rejected(self):
        agent, registry = self.make_agent([{"tool_calls": {"unexpected": "object"}}])

        answer = agent.reply("Inspect the server")

        self.assertIn("invalid tool-call list", answer)
        self.assertEqual(registry.calls, [])


if __name__ == "__main__":
    unittest.main()
