# Proposal

## Why

A live run of the Asok flow against the real Realtime API (`docs/live-test-findings.md`) showed six problems:
- a linked report erased the first caller's details, so the police briefing could not answer "how deep is the water?";
- the agent escalated without confirming the agency;
- the caller's name was never asked;
- the place-name list made speech-to-text insert words;
- the agent narrated filler;
- a ring was re-sent on every transcript line.

These undermine the demo's two promises: responders hear every caller's facts, and a second agency joins only on a human yes.

## What Changes

- **Per-caller details:** each report keeps its caller's name, summary and "hurt, trapped or in danger". The briefing facts list them per caller. The incident card still shows the newest summary.
- **Name question:** the intake asks for the caller's name together with the callback number, and `report_incident` takes an optional `caller_name`. A repeat report only for a name or number keeps the same summary.
- **Confirmed escalation:** the briefing agent must ask "To confirm: you want …?" and get a yes before `request_agency`.
- **No filler:** both agents are told not to narrate what they are about to do.
- **Shorter keyword list:** the demo's places only.
- **Fewer rings:** a ring is re-sent only when the ringing card changes.

Demo: police hears caller one's "knee-high" after caller two links, the agent asks "you want the rescue center, for a boat?" before ringing it, and each report on the dashboard carries the caller's name.

**Out of scope:** hiding names on the dashboard (callback numbers are already shown there; decide both together), and a model-based check of transcription quality.

## Capabilities

### New Capabilities
- `intake-and-briefing-quality`: what callers' facts survive linking, how names are collected, and the confirmation and ring rules found in live testing.

### Modified Capabilities
None. This adds to `add-officer-dispatch`, which is not archived yet. It changes behaviour inside that change's files (`incidents.py`, `server.py`, `agent.py`, `briefing.py`, `events.py`), so agree it with its owner before merging to `main`.

## Impact

- The code changes above, plus `language.py` (the keyword list).
- New `tests/test_findings_fixes.py`.
- Each report in the incident JSON gains `caller_name`, `summary` and `injuries`.
