# Scenario `ab2-browser-only-t1` — Capability — native Notes find

- Status: **fail**
- Mode: `browser-only`
- Profiles: P1, P2
- Notes: envelope_ok failed for desktop_find; count_gte 1 failed for desktop_find (count=0)

## Metrics

- wall_seconds: 7.321
- steps: 2
- model: claude-haiku-4-5-20251001
- prompt_tokens: 9552
- completion_tokens: 460
- total_tokens: 10012
- cached_tokens: 9529
- cost_usd: 0.004284650000000001
- usage_complete: True

## Agent final

```
PART 1 - COMPLETED:
Successfully navigated to http://127.0.0.1:50354/handoff.html
Confirmed page heading: 'Open Frame handoff'
Subheading: 'Hybrid market-validation fixture — browser-use reads this page; Open Frame finds native UI.'

PART 2 - UNABLE TO COMPLETE:
The task requires calling desktop_capture and desktop_find with query 'Notes' to find the native Notes app chrome. However, I only have access to browser DOM tools (navigate, click, input, extract, scroll, etc.). The desktop_capture and desktop_find functions are Open Frame tools that are not available in my current toolset.

I cannot inspect native desktop UI or access the Notes app as requested because these capabilities are outside my available browser DOM tools. To complete part 2, you would need to use Open Frame directly or provide access to those specific desktop capture/find functions.
```

## Open Frame envelopes

Count: 0
