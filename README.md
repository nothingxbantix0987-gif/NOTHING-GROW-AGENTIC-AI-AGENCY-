# NOTHING GROW – Local Multi-Agent Assistant

**Version:** 0.7.0 (sequential specialist workflow and review stage)  
**Goal:** A practical, local-first, ₹0 multi-agent assistant with an optional on-device language model.

## Agents and workflow

Five specialist roles: Research, Coding, Content, Business and General. The Master Agent can route tasks automatically or accept a selected specialist.

Version 0.7 adds a transparent three-stage workflow:
1. **Plan:** General role creates a short plan and identifies assumptions or missing evidence.
2. **Specialist draft:** selected specialist prepares the task-specific draft.
3. **Review and revision:** General role critiques the draft for unsupported claims, gaps, contradictions and uncertainty, then attempts a concise revision.

With local AI enabled, each stage makes a separate request to the same on-device model. This is sequential role prompting, not independent agents or independent model consensus. The small model can miss errors or introduce new ones. Review is not factual verification.

Template mode exposes the same stages, but explicitly says no AI critique or factual verification was performed.

## Capabilities and limitations

- Research structures evidence questions and verification plans; it does not browse or fetch live sources.
- Coding drafts code and test strategies; it does not execute code or edit repositories.
- Content creates original drafts and metadata.
- Business creates lean offers and validation plans; it does not contact customers.
- General plans and reviews drafts.
- Workflow returns stage-by-stage outputs, a deterministic text-quality review and execution/approval flags.

Deterministic review checks simple text patterns such as short drafts, placeholders, unsupported research claims and fictional team assumptions. It does not prove facts, logic, code or recommendations are correct.

## Local AI mode

The Termux setup uses llama.cpp and a Qwen3 0.6B Q4_0 GGUF model. Keep the server running in one Termux session:

```bash
llama-server -m ~/models/qwen3-0.6b-q4_0.gguf --host 127.0.0.1 --port 8080 -c 2048 -t 4
```

In another session:
```bash
python -m nothing_grow --ai --agent coding "Create a test strategy"
```

The workflow API:
```python
from nothing_grow.orchestrator import MasterAgent
result = MasterAgent().run_workflow("Create a test strategy", agent="coding", use_ai=True)
print(result)
```

The workflow makes three sequential local model requests. No cloud fallback is used.

## Setup and tests

```bash
pkg install python git
git clone https://github.com/nothingxbantix0987-gif/NOTHING-GROW-AGENTIC-AI-AGENCY-.git
cd NOTHING-GROW-AGENTIC-AI-AGENCY-
python -m unittest discover -s tests -v
python -m nothing_grow --list-agents
```

## Privacy and approval

- Core code uses only the Python standard library.
- No paid APIs, subscriptions, trial credits or billing are required.
- Local AI endpoint must use loopback (127.0.0.1 / localhost).
- No messages, publishing, spending, external account changes or code execution are performed.
- External actions remain disabled and require a separately implemented human approval gate.

## Honest limitations

The 0.6B model may produce shallow, incorrect or incomplete output. Three sequential prompts increase latency and do not guarantee better answers. Live web research, source retrieval, factual verification, code execution, publishing, background operation and Android app control are not included. All results require human review.
