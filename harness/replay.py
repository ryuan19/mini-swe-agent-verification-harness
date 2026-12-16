import hashlib
import json
import re
import shlex

from harness.record import write_json
from harness.verify import verify


def fingerprints(run_dir):
    digests = {}
    for name in ("base.tar", "candidate.patch", "suite.py"):
        path = run_dir / name
        if path.is_file():
            with path.open("rb") as stream:
                digests[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    return digests


def check_run(run_dir, suite_path):
    suite = run_dir / "suite.py"
    inputs = run_dir / "verification-inputs.json"
    if suite_path is not None and not inputs.exists():
        suite.write_bytes(suite_path.read_bytes())
        write_json(inputs, fingerprints(run_dir))
    if not inputs.exists():
        raise ValueError("Supply a trusted test suite for the first verification")
    if suite_path is not None and suite_path.read_bytes() != suite.read_bytes():
        raise ValueError("This run already has a different recorded test suite")
    if json.loads(inputs.read_text(encoding="utf-8")) != fingerprints(run_dir):
        raise ValueError("Recorded verification inputs have changed")
    result = verify(run_dir, suite.read_bytes())
    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    log = (run_dir / "verify.log").read_text(encoding="utf-8", errors="replace")
    first_failure = re.search(r"^(?:FAIL|ERROR): (.+)$", log, re.MULTILINE)
    lines = ["# Verification report", "", f"- Task: {run['task']}",
             f"- Base: `{run.get('base_commit', 'unavailable')}`",
             f"- Agent status: **{run['agent_status']}**",
             f"- Verifier verdict: **{result['verdict']}**",
             f"- Verification elapsed: {result['verify_seconds']} s"]
    if first_failure:
        lines.append(f"- First failing check: `{first_failure[1]}`")
    lines.extend(["", "```sh", f"verify-harness verify {shlex.quote(str(run_dir))}", "```", "",
                  "See `verify.log` for full check output."])
    (run_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return result
