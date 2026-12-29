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

    def run(self, task: str) -> dict:
        selected = self.choose_agent(task)
        result = self.agents[selected].run(task)
        result["master_agent"] = "NOTHING GROW Master"
        result["selected_agent"] = selected
        result["safety_note"] = (
            "Planning only: no accounts, messages, publishing, spending, "
            "code execution or external systems are accessed or changed."
        )
        return result
