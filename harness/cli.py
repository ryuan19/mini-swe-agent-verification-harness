import argparse
from pathlib import Path

from harness.record import record


def main():
    parser = argparse.ArgumentParser(prog="verify-harness")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Record a mini-swe-agent run")
    run.add_argument("repo", type=Path)
    run.add_argument("task", type=Path)
    run.add_argument("output", type=Path)
    run.add_argument("--model", help="LiteLLM model name. Omit for a scripted run.")
    args = parser.parse_args()
    result = record(args.repo, args.task, args.output, args.model)
    print(f"{result['agent_status']} ({args.output / 'run.json'})")
    return int(result["agent_status"] != "Submitted")
