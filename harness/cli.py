import argparse
from pathlib import Path

from harness.record import record
from harness.replay import check_run


def main():
    parser = argparse.ArgumentParser(prog="verify-harness")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Record a mini-swe-agent run")
    run.add_argument("repo", type=Path)
    run.add_argument("task", type=Path)
    run.add_argument("output", type=Path)
    run.add_argument("--model", help="LiteLLM model name. Omit for a scripted run.")
    run.add_argument("--guarded-edits", action="store_true", help="Offer version-checked line edits")
    run.add_argument("--engine", choices=("upstream", "custom"), default="upstream")
    run.add_argument("--max-calls", type=int, default=15)
    run.add_argument("--development-suite", type=Path, help="Allow one revision after development checks fail")
    check = commands.add_parser("verify", help="Check a recorded candidate patch")
    check.add_argument("output", type=Path)
    check.add_argument("suite", type=Path, nargs="?")
    args = parser.parse_args()
    if args.command == "verify":
        try:
            result = check_run(args.output, args.suite)
        except (OSError, ValueError) as error:
            parser.exit(2, f"verify-harness: {error}\n")
        print(f"{result['verdict']} ({args.output / 'verdict.json'})")
        return 0 if result["verdict"] == "pass" else 1 if result["verdict"] == "fail" else 2
    if args.max_calls < 1:
        parser.error("--max-calls must be positive")
    if args.development_suite is not None and args.engine != "custom":
        parser.error("--development-suite requires --engine custom")
    result = record(args.repo, args.task, args.output, args.model,
                    guarded_edits=args.guarded_edits, engine=args.engine, max_calls=args.max_calls,
                    development_suite=args.development_suite)
    print(f"{result['agent_status']} ({args.output / 'run.json'})")
    return int(result["agent_status"] != "Submitted")
