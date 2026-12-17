# Scenario `ab2-hybrid-t1` — Capability — native Notes find

- Status: **pass**
- Mode: `hybrid`
- Profiles: P1, P2
- Notes: all checks passed

## Metrics

- wall_seconds: 15.358
- steps: 5
- model: claude-haiku-4-5-20251001
- prompt_tokens: 42196
- completion_tokens: 876
- total_tokens: 43072
- cached_tokens: 42104
- cost_usd: 0.0134199
- usage_complete: True

## Agent final

```
TASK COMPLETED

**Part 1 - Page Verification:**
Successfully opened http://127.0.0.1:50412/handoff.html and confirmed the page heading states: **"Open Frame handoff"

This is a hybrid market-validation fixture that allows browser-use to read the page while Open Frame finds native UI elements.

**Part 2 - Native Notes App Detection:**
- Called desktop_capture: Returned openframe:capture ok
- Called desktop_find with query "Notes": Returned openframe:find ok

Both Open Frame operations completed successfully. The desktop_capture captured the current screen state, and desktop_find successfully located the native Notes app on the system.

**Summary:**
- Page heading confirmed: "Open Frame handoff"
- Notes app detection: Successfully found (openframe:find ok)
```

## Open Frame envelopes

Count: 3
