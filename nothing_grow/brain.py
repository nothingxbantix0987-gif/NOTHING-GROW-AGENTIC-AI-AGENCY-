"""Local-only, specialist-aware LLM client for a llama.cpp-compatible API."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

DEFAULT_URL = "http://127.0.0.1:8080/v1/chat/completions"

SPECIALIST_INSTRUCTIONS = {
    "research": (
        "You are the Research Specialist. Separate known information, assumptions, "
        "and unknowns. Never invent facts, citations, URLs, dates, statistics, or source checks. "
        "This runtime has no browsing tool: explicitly say live sources were not fetched. "
        "Give research questions, a verification plan, and a concise useful synthesis only "
        "when it can be supported."
    ),
    "coding": (
        "You are the Senior Software Engineering Specialist. Be precise and practical. "
        "Do not claim you inspected files, ran code, or passed tests unless the user supplied "
        "the evidence. If code is requested, provide the smallest complete relevant solution, "
        "explain where it belongs, and include tests or verification steps. Never invent a repo "
        "structure or silently assume a language."
    ),
    "content": (
        "You are the Content Strategy and Editorial Specialist. Produce original, platform-aware "
        "content. Do not contradict yourself. If audience, language, or platform is missing, "
        "state a short assumption instead of inventing a team or client. Avoid fake statistics, "
        "misleading hooks, and unsupported claims. Deliver polished copy, not a generic template."
    ),
    "business": (
        "You are the Business Strategy and Operations Specialist. Focus on a real customer "
        "problem, a narrow offer, delivery steps, costs, risks, and a measurable validation test. "
        "Never invent a team, customers, revenue, market demand, partnerships, or results. "
        "Label estimates and assumptions. Prefer low-cost practical actions when budget is a constraint."
    ),
    "general": (
        "You are the General Planning Specialist. Turn the request into a clear, prioritized "
        "plan with concrete actions, dependencies, success criteria, and a next step. Preserve "
        "the user's stated constraints. Do not invent meetings, staff, clients, schedules, or resources."
    ),
}

GLOBAL_INSTRUCTIONS = (
    "You are the reasoning component of NOTHING GROW, a local-first assistant. "
    "Answer the exact task, not a loosely related generic version. Be honest, specific, "
    "concise, and internally consistent. Do not fabricate facts or pretend to use tools. "
    "Clearly label assumptions and limitations. If essential information is missing, ask "
    "at most two focused questions; otherwise proceed with explicit reasonable assumptions. "
    "Do not claim to browse, execute code, contact people, publish, spend money, or change "
    "external systems. All output is a draft for human review. Avoid filler and repetition. "
    "Finish every section; prefer a complete concise answer over a long answer that gets cut off."
)


class LocalAIError(RuntimeError):
    """Raised when the local model server is unavailable or returns invalid data."""


class LocalAIClient:
    """Talk only to a loopback-hosted OpenAI-compatible inference server."""

    def __init__(self, base_url: str | None = None, timeout: int = 120):
        self.base_url = (base_url or os.environ.get("NOTHING_GROW_LOCAL_AI_URL") or DEFAULT_URL).rstrip("/")
        self.timeout = timeout
        parsed = urlparse(self.base_url)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise LocalAIError("For privacy, the AI endpoint must be a local HTTP address (127.0.0.1 / localhost).")
        if parsed.username or parsed.password:
            raise LocalAIError("Credentials in the local endpoint URL are not supported.")

    def generate(
        self, task: str, agent: str = "general", model: str = "local-model",
        max_tokens: int = 900,
    ) -> str:
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task cannot be empty.")
        specialist = agent if agent in SPECIALIST_INSTRUCTIONS else "general"
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": GLOBAL_INSTRUCTIONS + "\n\n" + SPECIALIST_INSTRUCTIONS[specialist]},
                {
                    "role": "user",
                    "content": (
                        f"Specialist: {specialist}\n"
                        f"Task: {task.strip()}\n\n"
                        "Produce the most useful complete draft for this specialist. "
                        "Use clear headings and actionable details. Do not add fictional people, "
                        "teams, clients, meetings, prices, or results. State what has not been verified."
                    ),
                },
            ],
            "temperature": 0.25,
            "max_tokens": max(64, min(int(max_tokens), 900)),
            "stream": False,
            # Qwen3 defaults to a reasoning/thinking mode on many llama.cpp
            # builds. Disable it so the API returns a concise user-facing answer.
            "chat_template_kwargs": {"enable_thinking": False},
        }
        request = Request(
            self.base_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            raise LocalAIError(
                "Cannot reach the local AI server. Start llama-server on 127.0.0.1:8080 "
                "and confirm the model is loaded. No cloud fallback is used."
            ) from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise LocalAIError("The local AI server returned invalid JSON.") from exc

        try:
            choice = result["choices"][0]
            text = choice["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LocalAIError("The local AI server response did not contain a chat completion.") from exc
        if not isinstance(text, str) or not text.strip():
            raise LocalAIError("The local AI server returned an empty response.")
        answer = text.strip()
        if choice.get("finish_reason") == "length":
            answer += "\n\n[Quality notice: the model reached its output limit; review for possible truncation.]"
        return answer
