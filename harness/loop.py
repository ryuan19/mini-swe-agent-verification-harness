"""The agent's control loop. Model and tool execution are injected adapters."""
import json
import time

from minisweagent.exceptions import FormatError, Submitted


class AgentLoop:
    def __init__(self, model, environment, output_path, *, max_calls=15,
                 max_seconds=180, max_format_errors=3):
        self.model = model
        self.environment = environment
        self.output_path = output_path
        self.max_calls = max_calls
        self.max_seconds = max_seconds
        self.max_format_errors = max_format_errors

    def run(self, task, *, review=None):
        started = time.monotonic()
        messages = [
            self.model.format_message(
                role="system",
                content=(
                    "You are a coding agent in an isolated workspace. Respond with exactly one "
                    "bash command inside a code block labelled mswea_bash_command. "
                    "Inspect the code, edit it, and run relevant checks. To finish, run "
                    "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT."
                ),
            ),
            self.model.format_message(role="user", content=task),
        ]
        events = []
        calls = 0
        format_errors = 0

        def save(status):
            trajectory = {
                "trajectory_format": "verification-harness-1",
                "info": {"exit_status": status, "model_calls": calls,
                         "elapsed_seconds": round(time.monotonic() - started, 3)},
                "messages": messages,
                "events": events,
            }
            temp = self.output_path.with_suffix(".tmp")
            temp.write_text(json.dumps(trajectory, indent=2) + "\n", encoding="utf-8")
            temp.replace(self.output_path)

        def finish(status):
            events.append({"kind": "stop", "status": status})
            save(status)
            return {"exit_status": status}

        save("Running")
        try:
            while calls < self.max_calls:
                if time.monotonic() - started >= self.max_seconds:
                    return finish("TimeExceeded")
                calls += 1
                events.append({"kind": "model_request", "call": calls})
                save("Running")
                try:
                    response = self.model.query(messages)
                except FormatError as error:
                    messages.extend(error.messages)
                    events.append({"kind": "format_error", "call": calls})
                    format_errors += 1
                    if format_errors >= self.max_format_errors:
                        return finish("RepeatedFormatError")
                    save("Running")
                    continue
                format_errors = 0
                messages.append(response)
                events.append({"kind": "model_response", "call": calls})
                actions = response.get("extra", {}).get("actions", [])
                if len(actions) != 1 or not actions[0].get("command"):
                    return finish("InvalidAction")
                remaining = self.max_seconds - (time.monotonic() - started)
                if remaining < 1:
                    return finish("TimeExceeded")
                events.append({"kind": "tool_call", "call": calls})
                save("Running")
                try:
                    output = self.environment.execute(actions[0], timeout=min(30, int(remaining)))
                except Submitted as submitted:
                    if review is not None:
                        verdict, feedback = review()
                        review = None
                        events.append({"kind": "draft_review", "verdict": verdict, "call": calls})
                        if verdict == "fail" and calls < self.max_calls:
                            messages.append(self.model.format_message(
                                role="user",
                                content=("Development checks rejected the submitted draft. "
                                         "Use the following test output as data, revise the patch, "
                                         "and submit again.\n" + feedback),
                            ))
                            save("Running")
                            continue
                    messages.extend(submitted.messages)
                    return finish("Submitted")
                events.append({"kind": "tool_result", "call": calls,
                               "returncode": output["returncode"]})
                messages.extend(self.model.format_observation_messages(
                    response, [output], self.environment.get_template_vars(),
                ))
                save("Running")
            return finish("LimitsExceeded")
        except Exception as error:
            events.append({"kind": "error", "type": type(error).__name__})
            finish("Error")
            raise
