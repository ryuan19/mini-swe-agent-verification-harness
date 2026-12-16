"""Observed any-pass and all-pass rates for exactly k trials per task."""
from collections import defaultdict

SCORED = {"pass", "fail", "no_patch", "patch_error"}


def summarize(rows):
    tasks = defaultdict(list)
    for row in rows:
        tasks[row["task"]].append(row["verdict"])

    complete = [verdicts for verdicts in tasks.values()
                if all(verdict in SCORED for verdict in verdicts)]
    return {
        "tasks": len(tasks),
        "fully_graded_tasks": len(complete),
        "any_pass_tasks": sum("pass" in verdicts for verdicts in complete),
        "all_pass_tasks": sum(all(verdict == "pass" for verdict in verdicts) for verdicts in complete),
        "ungraded_trials": sum(row["verdict"] not in SCORED for row in rows),
        "submitted_without_pass": sum(
            row["agent_status"] == "Submitted" and row["verdict"] in SCORED - {"pass"} for row in rows
        ),
        "passed_without_submission": sum(
            row["agent_status"] != "Submitted" and row["verdict"] == "pass" for row in rows
        ),
    }
