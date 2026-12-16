"""Run all fixtures and print the observed outcomes as a Markdown table."""
import argparse
import sys
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from harness.metrics import summarize
from harness.record import git, record, write_json
from harness.replay import check_run

ROOT = Path(__file__).resolve().parents[1]


def evaluate(output, model, jobs, trials=1, engine="upstream"):
    output.mkdir(parents=True, exist_ok=False)
    tasks = sorted((ROOT / "examples/tasks").glob("*.json"))

    # The scripted regression shares the discount prompt and grader.
    if model and trials > 1:
        tasks = [task for task in tasks if task.stem != "cart-regression"]

    def assess(item):
        task, trial = item
        relative = Path(task.stem)
        if trials > 1:
            relative /= f"trial-{trial:02d}"
        bundle = output / relative
        row = {"task": task.stem, "trial": trial, "bundle": relative.as_posix()}
        try:
            run = record(ROOT, task, bundle, model, engine=engine)
        except Exception as error:
            if not model:
                if isinstance(error, subprocess.CalledProcessError) and error.stderr:
                    print(error.stderr.decode(errors="replace"), file=sys.stderr)
                raise
            print(f"{relative}: {type(error).__name__}", file=sys.stderr)
            return {**row, "agent_status": "Error", "verdict": "run_error",
                    "error_type": type(error).__name__}
        suite = "cart-discount" if task.stem == "cart-regression" else task.stem
        result = check_run(bundle, ROOT / "examples/checks" / f"{suite}.py")
        return {**row, "agent_status": run["agent_status"],
                "agent_seconds": run["agent_seconds"], **result}

    server = subprocess.check_output(["docker", "version", "--format", "{{.Server.Version}}"], text=True).strip()
    cases = [(task, trial) for task in tasks for trial in range(1, trials + 1)]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(assess, cases))
    metrics = summarize(rows)
    write_json(output / "summary.json", {
        "schema_version": 2, "model": model or "scripted", "engine": engine, "trials_per_task": trials,
        "commit": git(ROOT, "rev-parse", "HEAD").decode().strip(),
        "jobs": jobs, "docker_server": server, "metrics": metrics, "runs": rows,
    })
    print("| Task | Trial | Agent status | Verifier | Verification (s) |")
    print("| --- | ---: | --- | --- | ---: |")
    for row in rows:
        seconds = row.get("verify_seconds")
        elapsed = f"{seconds:.3f}" if seconds is not None else "—"
        print(f"| {row['task']} | {row['trial']} | {row['agent_status']} | {row['verdict']} | {elapsed} |")
    graded = metrics["fully_graded_tasks"]
    print(f"\npass@{trials}: {metrics['any_pass_tasks']}/{graded}. "
          f"pass^{trials}: {metrics['all_pass_tasks']}/{graded}. "
          f"Fully graded tasks: {graded}/{metrics['tasks']}. "
          f"Ungraded trials: {metrics['ungraded_trials']}.")
    if not model:
        assert len(rows) == 6 * trials
        for row in rows:
            expected = "fail" if row["task"] == "cart-regression" else "pass"
            assert (row["agent_status"], row["verdict"]) == ("Submitted", expected), row
        regression = output / "cart-regression"
        if trials > 1:
            regression /= "trial-01"
        assert "test_shipping" in (regression / "report.md").read_text()
        assert check_run(regression, None)["verdict"] == "fail"

    return int(metrics["ungraded_trials"] > 0)


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return number


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--model")
    parser.add_argument("--jobs", type=positive, default=1)
    parser.add_argument("--trials", type=positive, default=1)
    parser.add_argument("--engine", choices=("upstream", "custom"), default="upstream")
    args = parser.parse_args()
    raise SystemExit(evaluate(args.output, args.model, args.jobs, args.trials, args.engine))
