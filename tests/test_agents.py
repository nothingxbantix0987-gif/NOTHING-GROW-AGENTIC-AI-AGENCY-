import unittest

from nothing_grow.agents import (
    BusinessAgent, CodingAgent, ContentAgent, GeneralAgent, ResearchAgent,
)
from nothing_grow.orchestrator import MasterAgent


class AgentTests(unittest.TestCase):
    def test_each_agent_returns_specialist_plan_without_execution(self):
        agents = [BusinessAgent(), CodingAgent(), ContentAgent(), GeneralAgent(), ResearchAgent()]
        for agent in agents:
            with self.subTest(agent=agent.name):
                result = agent.run("Complete a sample task")
                self.assertFalse(result["executed"])
                self.assertGreaterEqual(len(result["plan"]), 4)
                self.assertTrue(result["approval_required_for_external_actions"])

    def test_empty_agent_task_rejected(self):
        for agent in [CodingAgent(), ResearchAgent()]:
            with self.assertRaises(ValueError):
                agent.run(" ")

    def test_routes_coding(self):
        self.assertEqual(MasterAgent().choose_agent("debug my Python code"), "coding")

    def test_routes_content(self):
        self.assertEqual(MasterAgent().choose_agent("write a YouTube Shorts script"), "content")

    def test_routes_business(self):
        self.assertEqual(MasterAgent().choose_agent("prepare a client marketing plan"), "business")

    def test_routes_research(self):
        self.assertEqual(MasterAgent().choose_agent("research this topic"), "research")

    def test_routes_general(self):
        self.assertEqual(MasterAgent().choose_agent("help me organize my day"), "general")

    def test_route_uses_whole_words(self):
        self.assertEqual(MasterAgent().choose_agent("decode this message"), "general")

    def test_multiple_matches_use_highest_score(self):
        self.assertEqual(
            MasterAgent().choose_agent("research and compare coding software tests"),
            "coding",
        )

    def test_master_requires_approval_and_does_not_execute(self):
        result = MasterAgent().run("Plan a project")
        self.assertTrue(result["approval_required_for_external_actions"])
        self.assertFalse(result["executed"])
        self.assertIn("selected_agent", result)

    def test_master_rejects_empty_and_non_string_tasks(self):
        for task in ("", "   ", None):
            with self.subTest(task=task):
                with self.assertRaises(ValueError):
                    MasterAgent().run(task)


if __name__ == "__main__":
    unittest.main()
