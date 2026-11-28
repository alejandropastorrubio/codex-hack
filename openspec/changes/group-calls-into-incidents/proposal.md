# Proposal

## Why

In a Bangkok flood, several people call about the same building with overlapping, sometimes contradictory facts. The command operator needs one incident per emergency, with every caller's evidence kept, and must never see six trapped when two callers saw the same three. This is FloodLink's incident-intelligence step (`docs/floodlink-context.md`), serving Bangkok residents who call and the operator who approves a water rescue.

## What Changes

- Extract facts from each call report: hazard (flood, fire, hazard, other), people trapped or injured, vulnerable people, road access, water level, and immediate danger. Each fact keeps the caller's own words as evidence. Unknown stays unknown.
- Resolve the spoken location from a curated gazetteer of verified landmarks and labelled demo buildings. There is no public geocoder.
- Link a report to an incident only on strong evidence (same building, same hazard, within 60 min). A nearby report with only a landmark becomes a possible duplicate for the operator to merge.
- Combine facts without summing counts, and show conflicts.
- Flag urgent review from the first report.
- Produce a versioned English briefing for the operator call.

Demo (stages 1–3): callers A and B become one incident (three trapped, an elderly person, a blocked road) and one briefing.

**Out of scope:** voice calls, operator approval and its state machine, responder calls, the dashboard, the HTTP server, persistence, and Thai-language voice (FloodLink's demo is English).

## Capabilities

### New Capabilities
- `incident-linking`: extracts, locates and links call reports into incidents, and combines their facts with provenance.
- `operator-briefing`: turns an incident into a short, versioned spoken briefing for the command operator.

### Modified Capabilities
None.

## Impact

- `src/codex_hack/incidents/`, `fixtures/`, `scripts/replay_demo.py`, `tests/incidents/`.
- Defines the report input for the voice side and the incident JSON for the dashboard.
