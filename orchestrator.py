"""Master agent: routes tasks without performing external side effects."""
from .agents import ResearchAgent, CodingAgent, ContentAgent, GeneralAgent


class MasterAgent:
    def __init__(self):
        self.agents = {
            "research": ResearchAgent(),
            "coding": CodingAgent(),
            "content": ContentAgent(),
            "general": GeneralAgent(),
        }

    def route(self, task: str) -> str:
        text = task.lower()
        if any(word in text for word in ("research", "find sources", "investigate", "compare")):
            return "research"
        if any(word in text for word in ("code", "bug", "debug", "python", "program")):
            return "coding"
        if any(word in text for word in ("youtube", "short", "video", "script", "content")):
            return "content"
        return "general"

    def run(self, task: str):
        if not task or not task.strip():
            raise ValueError("Task cannot be empty.")
        agent_name = self.route(task)
        result = self.agents[agent_name].run(task.strip())
        return {
            "agency": "NOTHING GROW",
            "master_agent": "planner-v0.1",
            "selected_agent": agent_name,
            "result": result,
            "approval_policy": "External, account-changing, publishing, messaging, spending, or destructive actions require explicit human approval."
        }
