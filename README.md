# mini-swe-agent + verification harness

Record a coding-agent patch and check it in a separate workspace. The harness
uses the upstream mini-swe-agent loop pinned in `pyproject.toml`.

The agent can submit a patch that fails tests, and it can leave a valid patch
behind when it reaches its limits. Each run captures both signals so the
evaluation can measure the difference.

```text
Task + committed source  ->  mini-swe-agent  ->  patch + trajectory
Committed source + patch ->  fresh verifier  ->  test verdict + replay bundle
Trials + verdicts        ->  evaluator       ->  any-pass and all-pass rates
```

## Run the custom agent loop

```sh
verify-harness run . examples/tasks/cart-discount.json runs/custom --engine custom --guarded-edits
verify-harness verify runs/custom examples/checks/cart-discount.py
```

The custom engine owns the cycle in [harness/loop.py](harness/loop.py).
It builds the initial conversation, calls the model adapter, dispatches a
single bash action through the Docker adapter, appends the observation, and
decides when to stop. It checkpoints the transcript and lifecycle events
before model requests and tool calls and saves the terminal status. Artifacts
can replay grading after the run. Checkpoints support inspection of interrupted
runs.

The loop caps model calls, retries malformed responses up to its error budget,
and checks elapsed time at action boundaries. An in-flight model request uses
the provider adapter's timeout. mini-swe-agent supplies the existing provider
and Docker adapters. The upstream engine keeps its original prompt, behavior,
and trajectory format.

Use `--max-calls 1` to see the custom loop stop after drafting a patch,
then verify the candidate separately. Run the same deterministic fixtures
against either engine with `python examples/evaluate.py runs/fixtures --engine custom`
or `--engine upstream`. The fixture suite tests the execution paths and
does not compare live coding quality.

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

## Run the six-fixture demo

```sh
python examples/evaluate.py runs/scripted
```

This runs three cart cases and three scheduling cases. The evaluator scores the
same saved patch against the agent's terminal status and independent tests.
`Submitted` is mini-swe-agent's completion signal. The verifier checks whether
the patch actually meets the fixture's assertions.

In `cart-regression`, the scripted agent fixes integer division in the discount calculation and changes the
free-shipping threshold from 50 to 80. The discount and subtotal checks pass.
`test_shipping` fails because a cart above 50 now incurs a charge. Replay the
saved candidate with `verify-harness verify runs/scripted/cart-regression`.

See [evaluation results](examples/RESULTS.md) for observed outcomes and the
live evaluation command. These small fixtures demonstrate the harness behavior.
They do not estimate performance on real-world software engineering tasks.

## Measure reliability across trials

```sh
python examples/evaluate.py runs/repeated --trials 2 --jobs 2
```

Each trial starts from the committed baseline and saves its own replayable run
directory. The summary records the trial count, harness commit, model, Docker
version, timings, and separate counts of false completion and successful patches
without submission.

- **pass@k** is the fraction of fully graded tasks with a passing patch in at
  least one of the k attempts.
- **pass^k** is the fraction of fully graded tasks with a passing patch in all
  k attempts.
- A missing or invalid patch counts as a scored failure. Run errors and
  verifier timeouts are ungraded. The CLI reports coverage and exits nonzero
  for an incomplete evaluation.

Repeated live runs omit the duplicate cart discount prompt. The scripted demo
keeps the regression variant to exercise the grader. See
[evaluation results](examples/RESULTS.md) for the sample sizes and commands.

## Version-checked edits

Inspired by [Can Bölük’s oh-my-pi edit-tool experiment](https://x.com/_can1357/status/2021828033640911196),
this harness offers a line editor that checks the SHA-256 of the file read by
the agent. The version covers the whole file. An intervening change causes the
edit to fail, and the agent can read again and retry with current line numbers.

```sh
python examples/edit_demo.py runs/edit-demo
```

| Scripted strategy | Independent tests | Intervening line |
| --- | --- | --- |
| Edit using the old line number | Pass | Overwritten |
| Reject the stale edit, read again, and retry | Pass | Preserved |

Both edited files pass the Python tests because the overwritten line is a
comment. The demo checks the diff and the stale-edit message as separate
assertions. Each run saves a trajectory, patch, and verification report.

For a live run, pass `--guarded-edits` alongside `--model`. The harness offers
the editor through the existing bash tool. The normal bash interface remains
available for other commands. The version check handles intervening writes
between sequential actions and assumes no concurrent writer during the edit.
The scripted pair demonstrates the mechanism and does not estimate a model's
coding improvement.

## Give the agent one chance to repair a failed draft

```sh
python examples/repair_demo.py runs/repair-demo
```

The fourth model call submits a patch that passes the same held-out suite that
rejected the first draft. The first submission, candidate patch, development
verdict, and final trajectory are saved. The replay bundles let you inspect
both grades without invoking a model.

Use `--engine custom --development-suite PATH` to enable the policy on a normal
run. When the agent first submits, the harness snapshots the patch and runs the
development suite in a fresh container. A failed check adds at most 4,000 bytes
of its output to the conversation and offers one revision within the existing
model-call and elapsed-time budgets. Successful checks, verifier errors, and
exhausted budgets do not trigger a retry. The final grader stays separate and
runs via `verify-harness verify`. Choose its suite separately and keep it out of
the agent workspace.

The demo uses scripted model responses to prove the control flow and artifact
contract. The two grades illustrate a repair on one fixture.
