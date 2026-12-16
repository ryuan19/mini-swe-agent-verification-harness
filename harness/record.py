import json
import subprocess
import time
from pathlib import Path

from minisweagent.agents.default import DefaultAgent
from minisweagent.config import builtin_config_dir, get_config_from_spec
from minisweagent.models import get_model
from minisweagent.models.test_models import DeterministicModel, make_output

from harness import edit
from harness.docker import IMAGE, PLATFORM, workspace
from harness.loop import AgentLoop

SUBMIT = "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def record(repo: Path, task: Path, output: Path, model_name: str | None, *, guarded_edits=False, engine="upstream", max_calls=15):
    spec = json.loads(task.read_text(encoding="utf-8"))
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    manifest = {"schema_version": 1, "task": spec["id"], "model": model_name or "scripted",
                "image": IMAGE, "platform": PLATFORM, "agent_status": "Error"}
    manifest["engine"] = engine
    manifest["max_calls"] = max_calls
    manifest["guarded_edits"] = guarded_edits
    try:
        base = git(repo, "rev-parse", "HEAD").decode().strip()
        manifest["base_commit"] = base
        source = spec.get("source")
        manifest["source"] = source
        snapshot = git(repo, "archive", f"{base}:{source}" if source else base)
        (output / "base.tar").write_bytes(snapshot)
        config = get_config_from_spec(builtin_config_dir / "default.yaml")
        if model_name:
            model = get_model(config={**config["model"], "model_name": model_name,
                               "model_class": "litellm_textbased",
                               "model_kwargs": {"timeout": 45, "num_retries": 0}})
        else:
            model = DeterministicModel(outputs=[
                make_output("Apply scripted edit", [{"command": spec["script"]}], cost=0),
                make_output("Submit", [{"command": SUBMIT}], cost=0),
            ])
        with workspace(snapshot) as container:
            prompt = spec["prompt"]
            if guarded_edits:
                container.command("tee", "/opt/guarded_edit.py", data=Path(edit.__file__).read_bytes())
                prompt += (
                    "\nFor line replacements, use python /opt/guarded_edit.py read PATH, then "
                    "python /opt/guarded_edit.py replace PATH VERSION FIRST LAST REPLACEMENT. "
                    "Quote the replacement for bash. On a stale snapshot, read again before editing."
                )
            container.command("git", "init", "-q")
            container.command("git", "add", "-f", ".")
            container.command("git", "-c", "user.name=Harness", "-c", "user.email=harness@localhost",
                              "commit", "-qm", "Fixture baseline", "--allow-empty")
            baseline = container.command("git", "rev-parse", "HEAD").stdout.decode().strip()
            trajectory = output / "trajectory.json"
            if engine == "custom":
                agent = AgentLoop(model, container, trajectory, max_calls=max_calls)
            else:
                agent = DefaultAgent(
                    model, container, **{**config["agent"], "step_limit": max_calls,
                                         "wall_time_limit_seconds": 180},
                    output_path=trajectory,
                )
            try:
                manifest["agent_status"] = agent.run(prompt)["exit_status"]
            finally:
                container.command("git", "add", "-A", ".")
                patch = container.command("git", "diff", "--cached", "--binary", "--no-ext-diff",
                                          "--no-textconv", baseline, "--").stdout
                (output / "candidate.patch").write_bytes(patch)
    except Exception as error:
        manifest["error_type"] = type(error).__name__
        raise
    finally:
        manifest["agent_seconds"] = round(time.monotonic() - started, 3)
        write_json(output / "run.json", manifest)
    return manifest
