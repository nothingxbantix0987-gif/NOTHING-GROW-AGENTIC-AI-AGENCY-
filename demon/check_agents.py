"""Run short on-device smoke checks for all five DEMON specialist roles.

Usage:
    python -m demon.check_agents
    python -m demon.check_agents --repeat 2

This makes real requests to the local loopback Qwen server. It never uses a
cloud endpoint and never executes generated code or external actions.
"""
import argparse
import sys

from nothing_grow.brain import LocalAIClient, LocalAIError


TASKS = {
    "research": "Give a 3-step research plan for learning how solar panels work. State that live sources were not fetched.",
    "coding": "Give a short test strategy for a beginner Python calculator with add and subtract functions.",
    "content": "Write a short educational video hook and 3-point outline explaining what an API is.",
    "business": "Create a low-cost 3-step validation plan for a student offering simple poster design services.",
    "general": "Create a practical 3-step plan for finishing a small beginner programming project.",
}


def main():
    parser = argparse.ArgumentParser(description="Smoke-test all five local DEMON agents.")
    parser.add_argument("--repeat", type=int, choices=(1, 2), default=1,
                        help="Run each specialist once or twice (default: once).")
    args = parser.parse_args()

    client = LocalAIClient(timeout=180)
    failures = []
    total = len(TASKS) * args.repeat

    print(f"DEMON local agent check: {len(TASKS)} specialists × {args.repeat} round(s)")
    print("Endpoint: loopback local model only; no cloud fallback.\n")

    index = 0
    for round_number in range(1, args.repeat + 1):
        for agent, task in TASKS.items():
            index += 1
            print(f"[{index}/{total}] {agent.upper()} agent: running", flush=True)
            try:
                answer = client.generate(task, agent=agent, max_tokens=180)
                if not answer.strip():
                    raise LocalAIError("Empty output.")
                print(f"PASS - {agent}: {len(answer)} characters")
                print(answer)
            except (LocalAIError, ValueError, TypeError) as exc:
                failures.append((agent, str(exc)))
                print(f"FAIL - {agent}: {exc}")
            print("-" * 48, flush=True)

    passed = total - len(failures)
    print(f"SUMMARY: {passed}/{total} checks passed.")
    if failures:
        print("Failed checks:")
        for agent, error in failures:
            print(f"- {agent}: {error}")
        return 1
    print("All specialist roles returned non-empty local drafts.")
    print("Reminder: smoke checks confirm connectivity and output, not factual correctness.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
