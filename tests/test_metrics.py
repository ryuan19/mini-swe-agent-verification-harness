import unittest

from harness.metrics import summarize


class TrialMetricsTests(unittest.TestCase):
    def test_distinguishes_any_pass_all_pass_and_ungraded(self):
        outcomes = {
            "reliable": [("Submitted", "pass"), ("LimitsExceeded", "pass")],
            "intermittent": [("Submitted", "pass"), ("Submitted", "fail")],
            "unsolved": [("LimitsExceeded", "no_patch"), ("Submitted", "patch_error")],
            "incomplete": [("Submitted", "pass"), ("Submitted", "timeout")],
        }
        rows = [
            {"task": task, "agent_status": status, "verdict": verdict}
            for task, attempts in outcomes.items()
            for status, verdict in attempts
        ]
        self.assertEqual(summarize(rows), {
            "tasks": 4,
            "fully_graded_tasks": 3,
            "any_pass_tasks": 2,
            "all_pass_tasks": 1,
            "ungraded_trials": 1,
            "submitted_without_pass": 2,
            "passed_without_submission": 1,
        })
