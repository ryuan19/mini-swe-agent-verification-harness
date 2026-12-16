"""Run all fixtures and print the observed outcomes as a Markdown table."""
import argparse
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from harness.record import record, write_json
from harness.replay import check_run

ROOT = Path(__file__).resolve().parents[1]


def evaluate(output, model, jobs):
    output.mkdir(parents=True, exist_ok=False)
    tasks = sorted((ROOT / "examples/tasks").glob("*.json"))

    def assess(task):
        bundle = output / task.stem
        run = record(ROOT, task, bundle, model)
        suite = "cart-discount" if task.stem == "cart-regression" else task.stem
        result = check_run(bundle, ROOT / "examples/checks" / f"{suite}.py")
        return {"task": task.stem, "agent_status": run["agent_status"], **result}

    subprocess.run(["docker", "version", "--format", "{{.Server.Version}}"], check=True, capture_output=True)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(assess, tasks))
    write_json(output / "summary.json", {"model": model or "scripted", "runs": rows})
    print("| Task | Agent status | Verifier | Verification (s) |")
    print("| --- | --- | --- | ---: |")
    for row in rows:
        print(f"| {row['task']} | {row['agent_status']} | {row['verdict']} | {row['verify_seconds']:.3f} |")
    submitted = sum(row["agent_status"] == "Submitted" for row in rows)
    passed = sum(row["verdict"] == "pass" for row in rows)
    disagreements = sum((row["agent_status"] == "Submitted") != (row["verdict"] == "pass") for row in rows)
    print(f"\nSubmitted: {submitted}/{len(rows)}. Verified: {passed}/{len(rows)}. Disagreements: {disagreements}.")
    if not model:
        assert len(rows) == 6
        for row in rows:
            expected = "fail" if row["task"] == "cart-regression" else "pass"
            assert (row["agent_status"], row["verdict"]) == ("Submitted", expected), row
        regression = output / "cart-regression"
        assert "test_shipping" in (regression / "report.md").read_text()
        assert check_run(regression, None)["verdict"] == "fail"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--model")
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    evaluate(args.output, args.model, args.jobs)
