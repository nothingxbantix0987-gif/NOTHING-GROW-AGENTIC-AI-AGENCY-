import json
import unittest
from unittest.mock import patch

from nothing_grow.brain import LocalAIClient, LocalAIError


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


class LocalAIClientTests(unittest.TestCase):
    def test_rejects_non_loopback_endpoint(self):
        with self.assertRaises(LocalAIError):
            LocalAIClient("https://example.com/v1/chat/completions")

    def test_rejects_empty_task(self):
        with self.assertRaises(ValueError):
            LocalAIClient().generate(" ")

    @patch("nothing_grow.brain.urlopen")
    def test_generates_from_local_server_with_specialist_prompt(self, mock_urlopen):
        mock_urlopen.return_value = FakeResponse({
            "choices": [{"message": {"content": "A useful local draft."}, "finish_reason": "stop"}]
        })
        result = LocalAIClient().generate("Plan a project", agent="general")
        self.assertEqual(result, "A useful local draft.")
        request = mock_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:8080/v1/chat/completions")
        sent = json.loads(request.data.decode("utf-8"))
        self.assertIn("Specialist: general", sent["messages"][1]["content"])
        self.assertIn("Do not invent meetings", sent["messages"][0]["content"])
        self.assertEqual(sent["temperature"], 0.25)
        self.assertEqual(sent["max_tokens"], 256)
        self.assertEqual(sent["chat_template_kwargs"], {"enable_thinking": False})

    @patch("nothing_grow.brain.urlopen")
    def test_compact_agent_check_can_limit_output_tokens(self, mock_urlopen):
        mock_urlopen.return_value = FakeResponse({
            "choices": [{"message": {"content": "Short draft."}, "finish_reason": "stop"}]
        })
        LocalAIClient().generate("Check one agent", agent="coding", max_tokens=160)
        sent = json.loads(mock_urlopen.call_args.args[0].data.decode("utf-8"))
        self.assertEqual(sent["max_tokens"], 160)

    @patch("nothing_grow.brain.urlopen")
    def test_specialist_instruction_changes_by_agent(self, mock_urlopen):
        mock_urlopen.return_value = FakeResponse({
            "choices": [{"message": {"content": "Research draft."}, "finish_reason": "stop"}]
        })
        LocalAIClient().generate("Research topic", agent="research")
        sent = json.loads(mock_urlopen.call_args.args[0].data.decode("utf-8"))
        self.assertIn("never invent facts", sent["messages"][0]["content"].lower())
        self.assertIn("live sources were not fetched", sent["messages"][0]["content"])

    @patch("nothing_grow.brain.urlopen")
    def test_all_five_specialists_receive_distinct_role_instructions(self, mock_urlopen):
        agents = ("research", "coding", "content", "business", "general")
        for agent in agents:
            mock_urlopen.return_value = FakeResponse({
                "choices": [{"message": {"content": f"{agent} draft"}, "finish_reason": "stop"}]
            })
            result = LocalAIClient().generate("Prepare a short specialist work plan.", agent=agent)
            self.assertEqual(result, f"{agent} draft")
            sent = json.loads(mock_urlopen.call_args.args[0].data.decode("utf-8"))
            system_prompt = sent["messages"][0]["content"].lower()
            self.assertIn("specialist", system_prompt)
            self.assertIn(f"specialist: {agent}", sent["messages"][1]["content"].lower())
            self.assertEqual(sent["chat_template_kwargs"], {"enable_thinking": False})

    @patch("nothing_grow.brain.urlopen")
    def test_marks_output_limit_truncation(self, mock_urlopen):
        mock_urlopen.return_value = FakeResponse({
            "choices": [{"message": {"content": "Partial answer"}, "finish_reason": "length"}]
        })
        result = LocalAIClient().generate("Plan a project")
        self.assertIn("possible truncation", result)

    @patch("nothing_grow.brain.urlopen")
    def test_invalid_server_payload_is_rejected(self, mock_urlopen):
        mock_urlopen.return_value = FakeResponse({"unexpected": True})
        with self.assertRaises(LocalAIError):
            LocalAIClient().generate("Plan a project")


if __name__ == "__main__":
    unittest.main()
