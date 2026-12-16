# Fixture evaluation results

## Scripted baseline

| Task | Agent status | Verifier | Verification (s) |
| --- | --- | --- | ---: |
| cart-discount | Submitted | pass | 0.762 |
| cart-regression | Submitted | fail | 0.709 |
| cart-shipping | Submitted | pass | 0.731 |
| schedule-duration | Submitted | pass | 0.685 |
| schedule-order | Submitted | pass | 0.752 |
| schedule-overlap | Submitted | pass | 0.739 |

6/6 submitted, 5/6 verified, 1 disagreement.

## Live model

One run per task with Together's `Qwen/Qwen3.5-9B`. The two cart discount
entries ask the same question and use the same tests. The regression variant
only changes the scripted edit, so it contributes a second sample of that
prompt in the live run. The evaluator ran three tasks concurrently.

```sh
MSWEA_COST_TRACKING=ignore_errors python examples/evaluate.py runs/live \
  --model together_ai/Qwen/Qwen3.5-9B --jobs 3
```

Set `TOGETHER_API_KEY` in the host environment first. The cost-tracking option
allows the run to proceed when the upstream adapter cannot calculate cost.

| Task | Agent status | Verifier | Verification (s) |
| --- | --- | --- | ---: |
| cart-discount | Submitted | pass | 0.815 |
| cart-regression | Submitted | pass | 0.827 |
| cart-shipping | Submitted | pass | 0.769 |
| schedule-duration | Submitted | pass | 1.181 |
| schedule-order | LimitsExceeded | pass | 0.789 |
| schedule-overlap | Submitted | pass | 0.749 |

5/6 submitted, 6/6 verified, 1 disagreement.

The `schedule-order` candidate passed verification even though the run hit
an agent limit before submitting. The scripted run shows the opposite pattern
on `cart-regression`.

Raw verdicts and elapsed times are in [scripted.json](results/scripted.json)
and [live.json](results/live.json).
