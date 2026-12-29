"""Master agent that routes tasks to deterministic specialist planners."""
from .agents import (
    BusinessAgent, CodingAgent, ContentAgent, GeneralAgent, ResearchAgent,
)


class MasterAgent:
    def __init__(self):
        self.agents = {
            "research": ResearchAgent(),
            "coding": CodingAgent(),
            "content": ContentAgent(),
            "business": BusinessAgent(),
            "general": GeneralAgent(),
        }

    def choose_agent(self, task: str) -> str:
        text = task.lower()
        routes = {
            "coding": ("code", "python", "java", "bug", "debug", "program", "github", "software"),
            "content": ("content", "youtube", "shorts", "script", "caption", "video", "post"),
            "business": ("business", "client", "agency", "customer", "marketing", "revenue"),
            "research": ("research", "compare", "find facts", "sources", "analyse", "analyze"),
        }
        for agent_name, keywords in routes.items():
            if any(word in text for word in keywords):
                return agent_name
        return "general"

    def run(self, task: str) -> dict:
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Please provide a non-empty task.")
        selected = self.choose_agent(task)
        result = self.agents[selected].run(task)
        result["master_agent"] = "NOTHING GROW Master"
        result["approval_required_for_external_actions"] = True
        result["safety_note"] = (
            "This prototype only creates plans. It does not access accounts, "
            "publish content, send messages, spend money, or modify external systems."
        )
        return result
