# Proposal

## Why

When a fire breaks out in Bangkok, many residents call about the same building, and the fire crew needs one clear picture, not ten repeated calls. Our AI agent answers every call. This change condenses calls about the same event into one incident, so Bangkok residents get a fast answer and fire and rescue crews get one briefing.

## What Changes

- Classify each finished intake report (name, what, where, people) as fire (red), hazard (yellow), rescue (blue) or other (grey).
- Turn the spoken Thai location into map coordinates.
- Join an open incident of the same type nearby and recent, or open a new one. Answer before the agent's closing line, so the agent can say "already reported".
- Combine facts across callers: caller count, people trapped, severity. Unknowns stay unknown.
- Produce a Thai briefing per incident for the call to the firefighter.
- Expose the incidents as JSON for the dashboard.

Demo: three calls become two pins (red ×2 at Khlong Toei, yellow at Chatuchak), then one briefing call (`docs/demo-script.md`).

**Out of scope:** Twilio calls and speech, placing the outbound call, reading the firefighter's reply, the dashboard UI, the HTTP server, SMS, persistence, closing incidents.

## Capabilities

### New Capabilities
- `incident-grouping`: classifies and locates each call report, and attaches it to a new or existing incident.
- `incident-briefing`: condenses an incident into a spoken Thai briefing for fire and rescue crews.

### Modified Capabilities
None.

## Impact

New package `src/codex_hack/incidents/`, new fixtures in `fixtures/`, the `openai` dependency, `pytest` for development, and `OPENAI_MODEL` in `.env.example`. Defines the report input for the Twilio work and the incident JSON for the dashboard.
