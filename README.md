# mini-swe-agent Verification Harness

Record a coding-agent patch and check it in a separate workspace. The harness
uses the upstream mini-swe-agent loop pinned in `pyproject.toml`.

Requires Python 3.11+, Git, and Docker with Linux amd64 support.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -e .
verify-harness run . examples/tasks/cart-discount.json runs/cart-discount
```

The scripted backend exercises the upstream agent loop without credentials.
Supply `--model PROVIDER/MODEL` for a LiteLLM-backed run with provider credentials
set in the host environment. Agent commands run in a network-disabled Docker
container without host directory mounts or forwarded credentials.

`run.json` records the task, Git revision, image, agent status and elapsed time.
`base.tar` contains the Git snapshot, `trajectory.json` stores the upstream
trajectory, and `candidate.patch` contains the proposed Git diff. A run can fail
before producing some artifacts. Use a new output path for each run.
