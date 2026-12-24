# NOTHING GROW — Agentic AI Agency

**Tagline:** Building Intelligent Agents. Automating Real Work.

A phone-friendly, ₹0-first starter framework for coordinating small AI/workflow agents. This first version is deliberately transparent: the included agents use deterministic local logic and do **not** pretend to be an LLM or silently control your phone, GitHub, or YouTube account.

## What v0.1 does
- Master planner routes a task to a specialist.
- Research agent creates a structured research checklist.
- Coding agent creates a safe code-review/work breakdown.
- Content agent creates a YouTube short-form content brief.
- External or destructive actions are reserved for explicit human approval.
- CLI works with Python 3.10+; no API key, subscription, or paid service required.

## Run on Android (Termux)
1. Install Termux from a trusted source.
2. In Termux run: `pkg update && pkg install python git`
3. Clone this repository: `git clone https://github.com/nothingxbantix0987-gif/NOTHING-GROW-AGENTIC-AI-AGENCY-.git`
4. Enter the folder: `cd NOTHING-GROW-AGENTIC-AI-AGENCY-`
5. Run: `python -m nothing_grow "Plan a YouTube Short about AI agents"`
6. Test: `python -m unittest discover -s tests -v`

## Project structure
```
nothing_grow/
  __init__.py
  __main__.py
  orchestrator.py
  agents.py
tests/
  test_agents.py
.github/workflows/tests.yml
requirements.txt
```

## Important limitations
- v0.1 is a working local orchestration scaffold, not a fully autonomous general intelligence.
- Live web research, LLM reasoning, GitHub writes, YouTube publishing, and Android UI control are not enabled.
- Never put API keys, passwords, OAuth tokens, or private credentials in source files or chat.
- Any future connector that changes accounts, publishes content, spends money, deletes data, or sends messages must require explicit approval.

## Roadmap
1. v0.1: local planner, specialist agents, approval boundary, tests.
2. v0.2: optional model adapter, only if a genuinely free/local model is compatible with the device.
3. v0.3: GitHub read-only project analysis and reviewed patch proposals.
4. v0.4: YouTube content pipeline with preview and manual publish approval.

## License
MIT
