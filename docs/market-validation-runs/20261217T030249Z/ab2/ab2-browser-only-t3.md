# Scenario `ab2-browser-only-t3` — Capability — native Notes find

- Status: **fail**
- Mode: `browser-only`
- Profiles: P1, P2
- Notes: envelope_ok failed for desktop_find; count_gte 1 failed for desktop_find (count=0)

## Metrics

- wall_seconds: 7.586
- steps: 2
- model: claude-haiku-4-5-20251001
- prompt_tokens: 9552
- completion_tokens: 457
- total_tokens: 10009
- cached_tokens: 9529
- cost_usd: 0.00426465
- usage_complete: True

## Agent final

```
PART 1 - COMPLETE:
Heading confirmed: "Open Frame handoff" (found on page http://127.0.0.1:50392/handoff.html)
Page subtitle: "Hybrid market-validation fixture — browser-use reads this page; Open Frame finds native UI."

PART 2 - CANNOT COMPLETE:
I only have access to browser DOM tools (navigate, click, input, extract, scroll, wait, etc.). The requested operations require:
- desktop_capture: Capture native desktop UI
- desktop_find: Search for native apps like Notes in the desktop environment

These are native desktop/OS-level tools that are NOT available in my current toolset. I cannot inspect native desktop UI or find the Notes app using the tools provided. To complete part 2, you would need tools that can interact with the native operating system and desktop environment, not just the browser DOM.
```

## Open Frame envelopes

Count: 0
