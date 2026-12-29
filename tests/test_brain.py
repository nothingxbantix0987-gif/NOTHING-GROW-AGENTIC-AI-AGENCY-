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
    def test_generates_from_local_server(self, mock_urlopen):
        mock_urlopen.return_value = FakeResponse({
            "choices": [{"message": {"content": "A useful local draft."}}]
        })
        result = LocalAIClient().generate("Plan a project", agent="general")
        self.assertEqual(result, "A useful local draft.")
        request = mock_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:8080/v1/chat/completions")
        sent = json.loads(request.data.decode("utf-8"))
        self.assertIn("Specialist: general", sent["messages"][1]["content"])

    @patch("nothing_grow.brain.urlopen")
    def test_invalid_server_payload_is_rejected(self, mock_urlopen):
        mock_urlopen.return_value = FakeResponse({"unexpected": True})
        with self.assertRaises(LocalAIError):
            LocalAIClient().generate("Plan a project")


if __name__ == "__main__":
    unittest.main()
