# A/B comparison — ab2 (Capability — native Notes find)

- Thesis: `capability`
- Verdict: **capability** — Open Frame required: hybrid met the pass threshold; browser-only did not pass. Not an efficiency claim.

| Arm | pass_rate | n_pass | n_fail | n_blocked | median wall_s | median tokens | median $ | median steps |
|---|---|---|---|---|---|---|---|---|
| `browser-only` | 0 | 0 | 3 | 0 | 7.321 | 1.001e+04 | 0.004265 | 2 |
| `hybrid` | 1 | 3 | 0 | 0 | 15.36 | 4.307e+04 | 0.01342 | 5 |

Deltas are `hybrid - browser-only` (negative means hybrid cheaper/faster/fewer).

- Δ wall_seconds: 8.037
- Δ total_tokens: 3.306e+04
- Δ cost_usd: 0.009155
- Δ steps: 3

