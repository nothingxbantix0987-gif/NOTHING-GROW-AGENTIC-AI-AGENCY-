"""Local-only LLM client for a llama.cpp-compatible OpenAI API server."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


DEFAULT_URL = "http://127.0.0.1:8080/v1/chat/completions"


class LocalAIError(RuntimeError):
    """Raised when the local model server is unavailable or returns invalid data."""


class LocalAIClient:
    """Talk only to a loopback-hosted OpenAI-compatible inference server."""

    def __init__(self, base_url: str | None = None, timeout: int = 90):
        self.base_url = (base_url or os.environ.get("NOTHING_GROW_LOCAL_AI_URL") or DEFAULT_URL).rstrip("/")
        self.timeout = timeout
        parsed = urlparse(self.base_url)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise LocalAIError("For privacy, the AI endpoint must be a local HTTP address (127.0.0.1 / localhost).")
        if parsed.username or parsed.password:
            raise LocalAIError("Credentials in the local endpoint URL are not supported.")

    def generate(self, task: str, agent: str = "general", model: str = "local-model") -> str:
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task cannot be empty.")
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are the local reasoning component of NOTHING GROW. "
                        "Give useful, accurate, clearly structured drafts. State uncertainty. "
                        "Do not claim to have browsed, executed code, contacted anyone, "
                        "published content, or changed external systems. Ask for human review "
                        "before any consequential action."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Specialist: {agent}\nTask: {task.strip()}\nCreate a practical first draft.",
                },
            ],
            "temperature": 0.4,
            "max_tokens": 700,
            "stream": False,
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
            text = result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LocalAIError("The local AI server response did not contain a chat completion.") from exc
        if not isinstance(text, str) or not text.strip():
            raise LocalAIError("The local AI server returned an empty response.")
        return text.strip()
