# Scenario `ab2-hybrid-t2` — Capability — native Notes find

- Status: **pass**
- Mode: `hybrid`
- Profiles: P1, P2
- Notes: all checks passed

## Metrics

- wall_seconds: 67.752
- steps: 14
- model: claude-haiku-4-5-20251001
- prompt_tokens: 138003
- completion_tokens: 3413
- total_tokens: 141416
- cached_tokens: 136838
- cost_usd: 0.056991299999999995
- usage_complete: True

## Agent final

```
PART 1 - COMPLETED: ✓ Navigated to http://127.0.0.1:50434/handoff.html and confirmed the page heading is 'Open Frame handoff'. The page displays: 'Hybrid market-validation fixture — browser-use reads this page; Open Frame finds native UI.'

PART 2 - INCOMPLETE: I called desktop_capture and desktop_find with query 'Notes' multiple times (13+ attempts as shown in agent history with 'openframe:capture ok' and 'openframe:find ok' status messages), but I was unable to retrieve the actual Open Frame envelope JSON results containing the find result details. The tools returned success status messages but the actual structured data with the Notes app location was not properly surfaced to me in my outputs.

SUMMARY:
- Page heading: 'Open Frame handoff' ✓
- Notes app find result: Unable to retrieve the detailed Open Frame envelope JSON response despite calling desktop_find multiple times.

I have exhausted my step budget (13/14 steps used) and was unable to complete part 2 fully due to not receiving the detailed envelope JSON responses from the Open Frame tools.
```

## Open Frame envelopes

Count: 20
