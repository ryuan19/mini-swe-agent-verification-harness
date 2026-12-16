import argparse
from pathlib import Path

from harness.record import record
from harness.verify import verify


def main():
    parser = argparse.ArgumentParser(prog="verify-harness")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Record a mini-swe-agent run")
    run.add_argument("repo", type=Path)
    run.add_argument("task", type=Path)
    run.add_argument("output", type=Path)
    run.add_argument("--model", help="LiteLLM model name. Omit for a scripted run.")
    check = commands.add_parser("verify", help="Check a recorded candidate patch")
    check.add_argument("output", type=Path)
    check.add_argument("suite", type=Path)
    args = parser.parse_args()
    if args.command == "verify":
        result = verify(args.output, args.suite.read_bytes())
        print(f"{result['verdict']} ({args.output / 'verdict.json'})")
        return 0 if result["verdict"] == "pass" else 1 if result["verdict"] == "fail" else 2
    result = record(args.repo, args.task, args.output, args.model)
    print(f"{result['agent_status']} ({args.output / 'run.json'})")
    return int(result["agent_status"] != "Submitted")
