"""Run the same stale edit with and without a version check."""
import argparse
import json
import tempfile
from pathlib import Path

from harness.record import record
from harness.replay import check_run

ROOT = Path(__file__).resolve().parents[1]
READ = "python /opt/guarded_edit.py read cart.py | head -1 | cut -d ' ' -f 2"
CHANGE = r"""sed -i '6i\    # Preserve the subtotal calculation.' cart.py"""
REPLACEMENT = "    return subtotal(prices) * (1 - percent / 100)"


def run(output):
    fixture = json.loads((ROOT / "examples/tasks/cart-discount.json").read_text())
    suite = ROOT / "examples/checks/cart-discount.py"
    with tempfile.TemporaryDirectory() as directory:
        task = Path(directory) / "task.json"
        commands = {
            "line-number": rf"""{CHANGE}
sed -i '6c\{REPLACEMENT}' cart.py""",
            "version-checked": f"""
version=$({READ})
{CHANGE}
if python /opt/guarded_edit.py replace cart.py "$version" 6 6 '{REPLACEMENT}'; then
    echo 'Unexpected acceptance of stale edit'
    exit 1
fi
version=$({READ})
python /opt/guarded_edit.py replace cart.py "$version" 7 7 '{REPLACEMENT}'
""",
        }
        for name, script in commands.items():
            bundle = output / name
            task.write_text(json.dumps({**fixture, "script": script}))
            guarded = name == "version-checked"
            run_info = record(ROOT, task, bundle, None, guarded_edits=guarded)
            result = check_run(bundle, suite)
            print(f"{name}: {run_info['agent_status']} / {result['verdict']}")
            assert run_info["agent_status"] == "Submitted"
            patch = (bundle / "candidate.patch").read_text()
            if guarded:
                assert "stale snapshot" in (bundle / "trajectory.json").read_text()
                assert "+    # Preserve the subtotal calculation." in patch
                assert result["verdict"] == "pass"
            else:
                assert "+    # Preserve the subtotal calculation." not in patch
                assert result["verdict"] == "pass"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
