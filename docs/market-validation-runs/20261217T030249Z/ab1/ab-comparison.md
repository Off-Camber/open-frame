# A/B comparison — ab1 (Efficiency — web heading extraction)

- Thesis: `efficiency`
- Verdict: **efficiency** — Hybrid is cheaper on median cost_usd with pass rate at least as high as browser-only.
- Both arms used the same browser actions, and hybrid also had the desktop tools.

| Arm | pass_rate | n_pass | n_fail | n_blocked | median wall_s | median tokens | median $ | median steps |
|---|---|---|---|---|---|---|---|---|
| `browser-only` | 1 | 3 | 0 | 0 | 12 | 2.957e+04 | 0.01323 | 4 |
| `hybrid` | 1 | 3 | 0 | 0 | 10.27 | 3.259e+04 | 0.009853 | 4 |

Deltas are `hybrid - browser-only` (negative means hybrid cheaper/faster/fewer).

- Δ wall_seconds: -1.735
- Δ total_tokens: 3022
- Δ cost_usd: -0.003373
- Δ steps: 0

