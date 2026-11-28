# Proposal

## Why

After `add-browser-voice-intake` the agent takes an emergency report, but nothing happens with it. Reports need to reach responders, duplicates need merging, and responders need a fast way to pull in another agency.

## What Changes

- The intake agent turns a call into an incident and picks the first agency: police (191), ambulance (1669) or fire (199).
- A second caller about the same incident is recognised: the agent asks to confirm and adds the report to it.
- An officer web page for responders' phones. It rings when an incident arrives for the responder's agency.
- A briefing agent talks the responder through the incident. The responder accepts with an arrival time, declines, or asks for another agency, which the agent then rings.
- Responses are relayed to callers still on the line.
- A dispatch dashboard for the projector.

## Users and demo

Callers are Bangkok residents and visitors during monsoon floods, when many report the same street. Responders are Royal Thai Police, 1669 ambulance crews and BMA fire and rescue. Demo:
1. Caller one reports Asok junction flooded knee-high, with cars stalling.
2. Caller two reports the water rising there, with an elderly woman stuck in her car. The agent links the two reports.
3. The police teammate's phone rings. Once briefed, they ask the firefighters for a rescue boat.
4. The fire teammate's phone rings and they accept with "5 minutes".
5. The dashboard shows every step.

## Capabilities

### New Capabilities

- `incident-reporting`: calls become incidents, linked reports, caller updates.
- `officer-dispatch`: duty, ringing, briefing, decisions, escalation.
- `dispatch-dashboard`: the live operations view.

### Modified Capabilities

None.

## Out of scope

- Real phone numbers, maps, Thai-language conversations.
- Persistence, login, automatic re-dispatch after a decline.

## Impact

- Depends on `add-browser-voice-intake`; apply after it.
- New modules in `src/codex_hack/`; new pages `web/officer.html`, `web/dashboard.html`.
- Phones connect through a cloudflared HTTPS tunnel.
