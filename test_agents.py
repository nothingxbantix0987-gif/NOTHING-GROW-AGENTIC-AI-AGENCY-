import unittest
from nothing_grow.orchestrator import MasterAgent


class MasterAgentTests(unittest.TestCase):
    def setUp(self):
        self.master = MasterAgent()

    def test_routes_content(self):
        self.assertEqual(self.master.route("Create a YouTube Short"), "content")

    def test_routes_coding(self):
        self.assertEqual(self.master.route("Debug this Python code"), "coding")

    def test_routes_research(self):
        self.assertEqual(self.master.route("Research AI agent frameworks"), "research")

    def test_routes_general(self):
        self.assertEqual(self.master.route("Organize my tasks"), "general")

    def test_empty_task_rejected(self):
        with self.assertRaises(ValueError):
            self.master.run("   ")


if __name__ == "__main__":
    unittest.main()
