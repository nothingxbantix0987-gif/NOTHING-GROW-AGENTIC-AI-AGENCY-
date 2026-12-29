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

    def test_each_agent_returns_a_specialist_deliverable(self):
        expected = {
            "research": "research_brief",
            "coding": "engineering_work_item",
            "content": "content_draft",
            "business": "lean_business_brief",
            "general": "general_action_brief",
        }
        master = MasterAgent()
        for agent, kind in expected.items():
            with self.subTest(agent=agent):
                result = master.run("Create a sample project", agent=agent)
                self.assertEqual(result["deliverable"]["type"], kind)
                self.assertEqual(result["routing_mode"], "manual")
                self.assertFalse(result["executed"])

    def test_master_lists_all_specialists(self):
        self.assertEqual(
            MasterAgent().list_agents(),
            ["research", "coding", "content", "business", "general"],
        )

    def test_unknown_manual_agent_rejected(self):
        with self.assertRaises(ValueError):
            MasterAgent().run("sample task", agent="unknown")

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
