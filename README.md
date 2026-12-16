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

Verify with a trusted Python check suite kept outside the agent workspace.

```sh
verify-harness verify runs/cart-discount examples/checks/cart-discount.py
```

The verifier starts a fresh container, restores the archived base, applies the
patch, and writes `verdict.json` and `verify.log`. Exit code `0` means pass, `1`
means checks failed, and `2` indicates a missing patch, patch error, timeout, or
infrastructure error.

The first verification copies the suite to `suite.py` and records SHA-256 hashes
of the suite, base and candidate patch. The bytes of the suite identify the
exact version used. Copy the run directory and replay with the same version of
the harness and Docker. Replay verifies the hashes and invokes no model.

```sh
verify-harness verify runs/cart-discount
```

`report.md` shows the agent status, independent verdict, first failing unittest
when available, and reproduction command. Run bundles contain source code,
patches and trajectories. Use run bundles and suites from sources you trust.
