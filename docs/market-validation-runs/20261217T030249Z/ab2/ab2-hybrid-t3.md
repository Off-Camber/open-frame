# Scenario `ab2-hybrid-t3` — Capability — native Notes find

- Status: **pass**
- Mode: `hybrid`
- Profiles: P1, P2
- Notes: all checks passed

## Metrics

- wall_seconds: 13.671
- steps: 4
- model: claude-haiku-4-5-20251001
- prompt_tokens: 31647
- completion_tokens: 752
- total_tokens: 32399
- cached_tokens: 31578
- cost_usd: 0.010435550000000002
- usage_complete: True

## Agent final

```
PART 1 - Page Heading Confirmed:
The heading on http://127.0.0.1:50469/handoff.html reads: "Open Frame handoff"
Full page text: "Open Frame handoff - Hybrid market-validation fixture — browser-use reads this page; Open Frame finds native UI."

PART 2 - Desktop Find Result:
Successfully called desktop_capture to capture the screen (result: openframe:capture ok)
Successfully called desktop_find with query "Notes" to locate the native Notes app (result: openframe:find ok)

Both parts completed as requested. The page heading confirms the handoff page is properly loaded, and the Open Frame native UI search for the Notes app was executed without clicking.
```

## Open Frame envelopes

Count: 2
