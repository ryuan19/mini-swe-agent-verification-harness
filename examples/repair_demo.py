"""Grade the first submitted draft and the revision with the same held-out suite."""
import argparse
import json
import shutil
from pathlib import Path

from harness.record import record
from harness.replay import check_run

ROOT = Path(__file__).resolve().parents[1]


def run(output):
    task = ROOT / "examples/tasks/cart-regression.json"
    development = ROOT / "examples/checks/cart-development.py"
    held_out = ROOT / "examples/checks/cart-discount.py"
    result = record(ROOT, task, output, None, engine="custom", max_calls=4,
                    development_suite=development)
    original = output / "first-draft"
    comparison = output / "first-draft-held-out"
    comparison.mkdir()
    for name in ("run.json", "base.tar", "candidate.patch"):
        shutil.copyfile(original / name, comparison / name)
    before = check_run(comparison, held_out)
    after = check_run(output, held_out)
    trace = json.loads((output / "trajectory.json").read_text())
    reviews = [event for event in trace["events"] if event["kind"] == "draft_review"]
    assert reviews == [{"kind": "draft_review", "verdict": "fail", "call": 2}]
    assert trace["info"]["model_calls"] == 4
    assert result["agent_status"] == "Submitted"
    assert (before["verdict"], after["verdict"]) == ("fail", "pass")
    print("Held-out verdict: first draft fail → revised draft pass (4 model calls)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
