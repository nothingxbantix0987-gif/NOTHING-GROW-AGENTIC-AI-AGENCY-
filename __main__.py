"""Run with: python -m nothing_grow "your task"."""
import argparse
from .orchestrator import MasterAgent


def main():
    parser = argparse.ArgumentParser(description="NOTHING GROW local agent starter")
    parser.add_argument("task", nargs="+", help="Task for the Master Agent")
    args = parser.parse_args()
    output = MasterAgent().run(" ".join(args.task))
    result = output["result"]
    print(f"\n{output['agency']} | {output['master_agent']}")
    print(f"Agent: {output['selected_agent']}")
    print(f"\n{result.summary}")
    for key, value in result.details.items():
        print(f"- {key}: {value}")
    print(f"\nApproval policy: {output['approval_policy']}")


if __name__ == "__main__":
    main()
