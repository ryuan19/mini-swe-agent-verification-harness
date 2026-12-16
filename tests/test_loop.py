import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from minisweagent.exceptions import FormatError

from harness.loop import AgentLoop


class AgentLoopTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.trajectory = Path(directory.name) / "trajectory.json"
        self.model = Mock()
        self.model.format_message.side_effect = lambda **message: message
        self.model.format_observation_messages.return_value = [{"role": "tool", "content": "done"}]
        self.environment = Mock()
        self.environment.execute.return_value = {"returncode": 0, "output": ""}
        self.loop = AgentLoop(self.model, self.environment, self.trajectory, max_calls=2)

    def test_exhausted_budget_records_observations_and_stops(self):
        self.model.query.return_value = {"extra": {"actions": [{"command": "pwd"}]}}
        self.assertEqual(self.loop.run("Find the workspace")["exit_status"], "LimitsExceeded")
        self.assertEqual(self.model.query.call_count, 2)
        self.assertEqual(self.environment.execute.call_count, 2)
        trace = json.loads(self.trajectory.read_text())
        self.assertEqual(trace["info"]["model_calls"], 2)
        self.assertEqual(trace["events"][-1]["status"], "LimitsExceeded")
        self.assertEqual(trace["messages"][-1]["role"], "tool")

    def test_malformed_responses_consume_budget_without_running_a_tool(self):
        self.loop.max_format_errors = 2
        self.model.query.side_effect = FormatError({"role": "user", "content": "Use a bash block"})
        self.assertEqual(self.loop.run("Inspect the workspace")["exit_status"], "RepeatedFormatError")
        self.environment.execute.assert_not_called()

    def test_refuses_multiple_commands_from_one_response(self):
        self.model.query.return_value = {"extra": {"actions": [
            {"command": "pwd"}, {"command": "ls"},
        ]}}
        self.assertEqual(self.loop.run("Inspect the workspace")["exit_status"], "InvalidAction")
        self.environment.execute.assert_not_called()
