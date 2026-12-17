# Scenario `ab2-browser-only-t2` — Capability — native Notes find

- Status: **fail**
- Mode: `browser-only`
- Profiles: P1, P2
- Notes: envelope_ok failed for desktop_find; count_gte 1 failed for desktop_find (count=0)

## Metrics

- wall_seconds: 6.631
- steps: 2
- model: claude-haiku-4-5-20251001
- prompt_tokens: 9552
- completion_tokens: 365
- total_tokens: 9917
- cached_tokens: 9529
- cost_usd: 0.0038096500000000004
- usage_complete: True

## Agent final

```
Part 1 COMPLETE: Confirmed page heading is 'Open Frame handoff' at http://127.0.0.1:50373/handoff.html

Part 2 CANNOT COMPLETE: The user requested desktop_capture and desktop_find tools to locate the native Notes app. However, I only have access to browser DOM tools (navigate, click, input, extract, etc.). I do not have desktop capture or desktop find functions available in my tool set. The instructions explicitly state 'You have only browser DOM tools' which confirms I cannot inspect native desktop UI.

Final Answer:
- Page Heading: "Open Frame handoff"
- Open Frame find result: Unable to perform - desktop inspection tools not available to this agent
```

## Open Frame envelopes

Count: 0
