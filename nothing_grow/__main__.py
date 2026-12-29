"""Run with: python -m nothing_grow [--agent NAME] [--ai] "describe your task"."""
import argparse
import json
import sys

from .brain import LocalAIError
from .orchestrator import MasterAgent


def main():
    master = MasterAgent()
    parser = argparse.ArgumentParser(description="NOTHING GROW local multi-agent assistant")
    parser.add_argument("--agent", choices=master.list_agents(), help="Manually select a specialist")
    parser.add_argument("--ai", action="store_true", help="Use the local AI server at 127.0.0.1:8080")
    parser.add_argument("--list-agents", action="store_true", help="List available specialist agents")
    parser.add_argument("task", nargs="*", help="Task description")
    args = parser.parse_args()

    if args.list_agents:
        print("\n".join(master.list_agents()))
        return

    task = " ".join(args.task).strip()
    if not task:
        parser.error("provide a task, or use --list-agents")

    try:
        result = master.run(task, agent=args.agent, use_ai=args.ai)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (ValueError, LocalAIError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(2)


if __name__ == "__main__":
    main()
