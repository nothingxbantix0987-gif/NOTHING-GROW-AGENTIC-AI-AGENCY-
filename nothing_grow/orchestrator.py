"""Master agent with transparent, deterministic specialist routing."""
import re

from .agents import (
    BusinessAgent, CodingAgent, ContentAgent, GeneralAgent, ResearchAgent,
)


class MasterAgent:
    ROUTES = {
        "coding": {
            "code", "coding", "python", "java", "bug", "debug", "program",
            "github", "software", "test", "error", "repository",
        },
        "content": {
            "content", "youtube", "shorts", "script", "caption", "video",
            "post", "thumbnail", "reel", "voiceover",
        },
        "business": {
            "business", "client", "agency", "customer", "marketing",
            "revenue", "service", "pricing", "sales", "restaurant",
        },
        "research": {
            "research", "compare", "sources", "evidence", "investigate",
            "facts", "study", "analysis", "analyse", "analyze",
        },
    }

    def __init__(self):
        self.agents = {
            "research": ResearchAgent(),
            "coding": CodingAgent(),
            "content": ContentAgent(),
            "business": BusinessAgent(),
            "general": GeneralAgent(),
        }

    @staticmethod
    def _tokens(task: str) -> set[str]:
        return set(re.findall(r"[a-z0-9]+", task.lower()))

    def choose_agent(self, task: str) -> str:
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Please provide a non-empty task.")
        tokens = self._tokens(task)
        scores = {
            name: len(tokens.intersection(keywords))
            for name, keywords in self.ROUTES.items()
        }
        best = max(scores, key=scores.get)
        return best if scores[best] else "general"

    def list_agents(self) -> list[str]:
        """Return specialist identifiers in stable display order."""
        return ["research", "coding", "content", "business", "general"]

    def run(self, task: str, agent: str | None = None) -> dict:
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Please provide a non-empty task.")
        selected = agent or self.choose_agent(task)
        if selected not in self.agents:
            raise ValueError(
                f"Unknown agent '{selected}'. Choose one of: {', '.join(self.list_agents())}"
            )
        result = self.agents[selected].run(task)
        result["master_agent"] = "NOTHING GROW Master"
        result["selected_agent"] = selected
        result["routing_mode"] = "manual" if agent else "automatic"
        result["safety_note"] = (
            "Planning only: no accounts, messages, publishing, spending, "
            "code execution or external systems are accessed or changed."
        )
        return result
