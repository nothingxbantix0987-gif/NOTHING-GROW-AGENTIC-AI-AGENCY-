import unittest

from nothing_grow.agents import CodingAgent, ResearchAgent
from nothing_grow.orchestrator import MasterAgent


class AgentTests(unittest.TestCase):
    def test_agent_returns_plan_without_execution(self):
        result = CodingAgent().run("Fix a typo")
        self.assertFalse(result["executed"])
        self.assertGreater(len(result["plan"]), 0)

    def test_empty_agent_task_rejected(self):
        with self.assertRaises(ValueError):
            ResearchAgent().run(" ")

    def test_routes_coding(self):
        self.assertEqual(MasterAgent().choose_agent("debug my Python code"), "coding")

    def test_routes_content(self):
        self.assertEqual(MasterAgent().choose_agent("write a YouTube Shorts script"), "content")

    def test_routes_business(self):
        self.assertEqual(MasterAgent().choose_agent("prepare a client marketing plan"), "business")

    def test_routes_research(self):
        self.assertEqual(MasterAgent().choose_agent("research this topic"), "research")

    def test_master_requires_approval_for_external_actions(self):
        result = MasterAgent().run("Plan a project")
        self.assertTrue(result["approval_required_for_external_actions"])
        self.assertFalse(result["executed"])

    def test_master_rejects_empty_task(self):
        with self.assertRaises(ValueError):
            MasterAgent().run("")


if __name__ == "__main__":
    unittest.main()
