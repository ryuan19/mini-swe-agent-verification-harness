import json
import subprocess
import time

from harness.docker import IMAGE, PLATFORM, workspace
from harness.record import write_json


def verify(run_dir, suite):
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    if (manifest['schema_version'], manifest['image'], manifest['platform']) != (1, IMAGE, PLATFORM):
        raise ValueError("Unsupported run schema or verifier runtime")
    started = time.monotonic()
    result = {"verdict": "error"}
    log = b""
    try:
        patch = (run_dir / "candidate.patch").read_bytes()
        if not patch:
            result["verdict"] = "no_patch"
        else:
            with workspace((run_dir / "base.tar").read_bytes()) as container:
                applied = container.command("git", "apply", "--binary", "-", data=patch, check=False)
                if applied.returncode:
                    result["verdict"] = "patch_error"
                    log = applied.stderr
                else:
                    container.command("mkdir", "/checks")
                    container.command("tee", "/checks/check.py", data=suite)
                    checked = container.command("python", "-I", "-B", "/checks/check.py", check=False,
                                                timeout=60)
                    log = checked.stdout + checked.stderr
                    result.update(verdict="pass" if checked.returncode == 0 else "fail",
                                  check_exit_code=checked.returncode)
    except subprocess.TimeoutExpired:
        result["verdict"] = "timeout"
    except (OSError, subprocess.CalledProcessError) as error:
        result["error_type"] = type(error).__name__
        log = getattr(error, "stderr", None) or str(error).encode()
    result["verify_seconds"] = round(time.monotonic() - started, 3)
    (run_dir / "verify.log").write_bytes(log)
    write_json(run_dir / "verdict.json", result)
    return result
