# What we submitted

The hackathon asked for a problem, target users, impact, scalability and the use of Codex ([context](hackathon.md)). These sections were in the README on the day, 28 November 2026.

## Why

During a flood, reports reach the authorities in pieces. Several people call about the same street, each with part of the picture, and someone has to work out what happened, where, who is in danger and which agency should go. Thailand already runs flood hotlines and coordinates rescue teams, hospitals and local agencies during floods ([Thai PRD, 27 Nov 2025](https://thailand.prd.go.th/en/content/category/detail/id/43/cid/2078/iid/448197), [IFRC field report](https://go.ifrc.org/field-reports/18599)). The slow part is turning many voices into one shared picture and getting it to the people who can act.

It is a **simulation**: teammates play the callers and responders, and no real emergency number is ever called. It works in **English and Thai** (the live demo is in English).

**Who it is for**

- Residents and visitors who need to report an emergency by voice, with nothing to install.
- Call-takers and command-centre staff, who have to merge overlapping reports without counting the same people twice.
- Police and rescue responders in the field, who need the facts in seconds on the phone they already carry.

## Impact

- **One incident, many voices.** Every call about the same flood lands on one incident with each report attached, so responders are not sent twice and people are not counted twice.
- **The facts travel with the alert.** The responder is briefed by voice as they answer and can ask questions; the answers come only from what callers actually said.
- **Callers are not left guessing.** A caller who stays on the line hears when a unit accepts and when it expects to arrive. They are never told help is coming before someone accepts.
- **A record of every decision.** Who was alerted, who accepted, who handed over to whom and why, with times.

We have not measured response times and do not claim any. The numbers to measure in a pilot are time from first report to first ring, from ring to answer, and from hand-over to acceptance.

## Scalability

| Prototype today | Next step |
|---|---|
| State in memory, one process on a laptop | A database and several workers. The data model (incident, reports, one assignment per agency) is already separate from the voice transport |
| Calls from a web page | A phone number in front of the same agents and tools, with Twilio Media Streams. Groundwork in [twilio-setup.md](twilio-setup.md) |
| English on stage; Thai and bilingual modes built in | Thai evaluated with native speakers and Bangkok place names |
| Two agencies, police and rescue center | Agencies as configuration, each with capabilities and availability: ambulance, volunteer rescue, shelters |
| No map | Flood layers from [GISTDA open APIs](https://disaster.gistda.or.th/services/open-api?type=flood) and a gazetteer of verified landmarks |

Running cost follows call minutes (OpenAI Realtime audio and transcription). This build has no telephony cost.

## Built on Codex

The build log, one line per notable task, is in [codex-usage.md](codex-usage.md). Codex and Claude Code share the same rules ([AGENTS.md](../AGENTS.md)) and the same spec-driven workflow (OpenSpec skills in `.agents/skills/`).

| Part | Model / tool |
|---|---|
| Intake and briefing voice agents | OpenAI Realtime (`gpt-realtime-2.1`), WebRTC from the browser with a server-side connection for tools |
| Live transcripts | `gpt-live-transcribe` |
| Specs, tasks and reviews | OpenSpec changes in `openspec/changes/`, worked by the coding agents |
