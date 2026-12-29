"""Run with: python -m nothing_grow"""
import json
import sys
from .orchestrator import MasterAgent


def main():
    task = " ".join(sys.argv[1:]).strip()
    if not task:
        print("Usage: python -m nothing_grow \"describe your task\"")
        raise SystemExit(2)
    try:
        print(json.dumps(MasterAgent().run(task), indent=2))
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(2)


if __name__ == "__main__":
    main()
