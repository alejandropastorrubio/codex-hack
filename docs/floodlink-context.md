# naga (formerly FloodLink) — shared product and technical context

**Date:** 28 November 2026 | **Status:** Aligned with the team's OpenSpec design on 28 Nov 2026 (`add-browser-voice-intake`, `add-officer-dispatch`). Partly implemented; not operationally validated.

**Audience:** All coding agents and human contributors working in `alejandropastorrubio/codex-hack`.

Read this document before making architectural changes. It holds product context, the demo story and the rules every contribution follows. Build-level behaviour lives in OpenSpec: `openspec/changes/<id>/` (proposal, specs, design, tasks) while in progress, and `openspec/specs/` once archived. If this document and an OpenSpec change disagree, say so; do not silently pick one. When a decision changes, update this document in the same commit.

## 0. Decisions (28 Nov 2026)

These decisions replace the first draft of this document (TypeScript, Twilio phone numbers, Supabase, live map).

| Topic | Decision | Replaces |
|---|---|---|
| Voice channel | Citizens talk to the agent from a web page (WebRTC to OpenAI Realtime). Responders are rung on an officer web page on their own phone and briefed by voice there. No phone numbers in the demo build. | Twilio numbers for citizens, the command officer and the rescue unit |
| Stack | Python 3.12 with uv, FastAPI, one process on the presenter's laptop, state in memory, static HTML pages in `web/`, Server-Sent Events, a cloudflared tunnel so phones can reach the laptop over HTTPS. | TypeScript/Node, Supabase, Next.js, Railway/Vercel |
| Roles | Three roles: civilian callers, police (191) and the rescue center (199). No ambulance role. Every new incident goes to police first, whatever the caller says; the police responder decides whether to pass it to the rescue center, and the briefing recommends it when someone is trapped, hurt or in danger, or there is a fire. The rescue center goes. A second caller about the same incident is told the rescue center is on the way and never reaches police (decided 28 Nov 2026). | One command officer plus "Water Rescue 01" |
| Human approval | A second agency is rung only when a responder asks for it during their briefing. The agent rings it straight away, without asking the responder to confirm, says which agency it alerted, and the server records who asked, the reason and the time. | Separate approval UI with scoped approval records |
| Call script | Speed and urgency first (decided 28 Nov 2026 after rehearsals). Agents sound like a dispatcher under pressure: short, firm, no pleasantries, voice at 1.3x (1.5x tried and dropped) so the demo fits three minutes; only the essentials are said. They never repeat answers, read anything back or ask to confirm anything, at any step. A repeat caller is linked without a question and told the incident is already reported: the agent decides the match, never the caller. No callback number: callers use a web page. The briefing opening ends by asking accept and arrival minutes. | Callback number, location read back for confirmation, linking question, agency confirmed before escalating |
| Map | The dispatch dashboard (`add-officer-dispatch`) has no map. A separate police command page (`add-police-command-dashboard`, `/web/command/`) shows calls on a MapLibre map of Bangkok with a lettered survey grid, shaded by call count (decision of 28 Nov 2026). | Live MapLibre map at the centre of the dashboard; "no map in this build" |
| Scenario | Flooding at Asok junction (Sukhumvit Road), two callers, an elderly woman stuck in her car. | Trapped people in a building near Wat Arun |
| Recording | Police see a short clip of each call on the command page. Demo clips are synthetic voices of fictional callers. Live clips, when added, are the caller's own microphone recorded by the caller page, consenting teammates only (decision of 28 Nov 2026). | Transcripts only; Twilio call recordings |
| Language | **Thai and English both work.** Every agent has three modes: `en`, `th` and `both` (answers in whichever language the caller or responder speaks). Set `FLOODLINK_LANGUAGE`, or add `?lang=th` to a page for one call. **The live demo runs in English** (`en`, the default) for reliability on stage; Thai is there because naga is for Thailand. Incident fields stay in English so every responder can read every incident; transcripts keep the language spoken. See `add-thai-language-option`. | English only, Thai as future work |
| Name | **naga** (นาค), the river guardian of Thai legend. Logo: lowercase Space Mono with a water-blue drop as the full stop, in `web/img/brand/` (decision of 28 Nov 2026; a Thai-flag full stop was tried first and dropped). The agents still greet callers with "Bangkok emergency line", and file names, `FLOODLINK_LANGUAGE` and browser storage keys keep the old name. | FloodLink |
| Real phone numbers | Later work. If added, the preferred path is Twilio Media Streams with the OpenAI Agents SDK (Python example `examples/realtime/twilio`), reusing the same agents and tools. | — |

## 1. Product thesis

**naga — from a citizen's voice to a coordinated rescue.**

During a flood, fragmented reports reach authorities with partial, overlapping, contradictory or outdated information. Operators need to extract actionable facts, identify the location, avoid counting the same people twice, assess urgency and pull in the right responders. naga is an AI-assisted intake and coordination layer that connects citizens and responders by voice and shows the whole picture on one live dashboard.

The differentiator is the closed loop across humans, not a phone bot, a chatbot or a transcript on its own:

1. A citizen opens the naga call page and talks to the intake agent, which collects what happened, where, and who is hurt or trapped, and turns the call into an incident.
2. The on-duty police responder (every incident goes to police first) gets a ring on the officer page on their phone. A briefing agent tells them, by voice, what the caller reported.
3. The police responder passes the incident to the rescue center. The agent rings it straight away, the handover is recorded, and the rescue center responder's phone rings with a briefing that says who passed it on and why.
4. The rescue center responder accepts with an arrival time. A caller still on the line hears it.
5. A second citizen reports the same flood. The agent recognises the incident already reported and, without asking, adds the call as a second report; nobody is rung, and the caller hears that the rescue center is already on the way and how many minutes are left. The dashboard shows every step with the people and times involved.

**What success looks like:** two live caller conversations; one correctly linked incident; one live police briefing; one recorded, human-requested handover to the rescue center; one acceptance with an arrival time on the live dashboard; one repeat caller told a unit is on the way without reaching police. No app installation for anyone. No hardcoded final answer or manually toggled status passed off as live AI.

**Non-goals:** replacing official emergency numbers, automated dispatch without human decisions, emergency medical diagnosis, certified flood prediction, nationwide production deployment, routing through floodwater, proving that lives were saved, or integrating with live public-safety systems in this hackathon. This is a controlled simulation with consenting teammates and fictional victims. Never call emergency numbers or real third-party responders. In the demo the intake agent answers as a Bangkok emergency line because the scenario simulates one; the product must not be advertised to the public as an emergency service, and the pitch and README say it is a simulation.

## 2. Research: real-world context and positioning

Thailand is a justified setting. The Thai Public Relations Department documented an NHSO flood-assistance hotline for Hat Yai/Songkhla and other flood-affected areas on 27 Nov 2025, with coordination across rescue teams, hospitals and local agencies [R1]. Government reporting also documents evacuation and rescue coordination [R2]. An IFRC field report describes boats, local authorities, police and other agencies involved in flood response [R3]. Thai government guidance describes DDPM's existing flood-assistance hotline and LINE channel and calls for multiagency communication [R4]. GISTDA publishes flood-related geospatial open APIs [R5].

These sources support the *existence of the coordination workflow and the relevance of water rescue*. They do not establish that authorities lack equivalent software or that naga is better than their existing systems. Do not claim adoption, partnership, access to emergency dispatch infrastructure, or a measured reduction in response time. The prototype could complement a command centre; it does not replace emergency services. Police being briefed first is a demo choice, not a claim that police alone command Thai flood response.

Potential ecosystem: local disaster management (DDPM), the municipal command centre (BMA in Bangkok), fire and water rescue, emergency medical responders, trained volunteer rescue organisations, shelters and road authorities. Model them as agencies with capabilities and availability, not numbers to dial. The rescue center with a boat is the best demo escalation because a boat and a flooded road are concrete.

Related approaches: public emergency lines and DDPM's LINE channel [R4]; satellite flood maps from GISTDA [R5] and Copernicus EMS [R6]; Floodboard's public flood dashboard [R7]. naga's proposed contribution is linking citizen testimony to human-requested coordination with closed-loop acknowledgement. This is a positioning hypothesis, not a novelty search.

## 3. Demo story and stage choreography

Setting: Asok junction, where Sukhumvit Road crosses Asok Montri Road in Bangkok, during monsoon flooding. Incident IDs, people and vehicles are invented. Label the scenario and the responders as simulated. Use Thai context without fabricating real people or events.

| Stage | Conversation | Expected server and dashboard effect |
|---|---|---|
| 0 | Police and rescue center teammates open `/police` and `/rescue` on their phones and go on duty. | Dashboard lists the on-duty responders under police and rescue center. No incidents. |
| 1 | Caller one (laptop call page): Asok junction is flooded knee-high and cars are stalling; nobody is hurt. | Incident created: flood, Asok junction, no injuries, one report. Dispatched to police: the police phone rings. |
| 2 | Police answers. The briefing agent says, unprompted, that Asok junction is flooded and cars are stalling, and asks whether police accepts. Police passes it to the rescue center ("this needs a boat and a pump, give it to the rescue center"). The agent alerts it without asking police to confirm and says goodbye. | Police line: handed over to the rescue center; police is not rung again. Rescue center line: ringing, "requested by" the police responder with their reason. |
| 3 | The rescue center answers. The briefing opens with who passed it on and why. It accepts with "5 minutes". Caller one, if still on the line, hears it. | Rescue center line: accepted, responder name, 5 min. |
| 4 | Caller two: the water is rising fast at Asok and an elderly woman is stuck in her car. The agent recognises the flooding already reported at Asok junction and, without asking, says it is already reported and the rescue center is on the way, with the minutes left. | Second report linked to the same incident; summary now includes the trapped woman. Nobody is rung: the call never reaches police. |
| 5 | The presenter walks the dashboard. | Every step and transcript visible on the dashboard. |

Target duration: under 3 minutes, subject to model latency. Everyone acts it as a real emergency: callers and responders talk fast, short and under stress, and the agents answer in the same register. Callers call one at a time in the demo; the design does not depend on it.

Four contributors: caller (both calls from the laptop, or one teammate each), police on one phone, the rescue center on another, and the presenter on the dashboard. Responder phones use earphones so they do not pick up the laptop speakers. Keep the officer page in the foreground; phones pause background tabs.

Unscripted element: caller two may add or change details; the rescue center may give a different arrival time or decline; a ring may time out. The system must reflect what was actually said: declines and timeouts show as such, and nothing is re-dispatched automatically. Never make up a unit or an arrival time.

## 4. Architecture

One FastAPI process on the presenter's laptop serves every page and holds all state. Voice audio flows directly between each browser and OpenAI; the server never carries audio. For every call the server attaches a server-side connection to the same OpenAI call (the "sideband"), through which it receives transcripts and tool calls and sends tool outputs and updates.

```mermaid
flowchart TD
    CP["Caller page (laptop)"] -- WebRTC voice --> IA["OpenAI Realtime: intake agent"]
    OP["Officer page (responder phones)"] -- WebRTC voice --> BA["OpenAI Realtime: briefing agent"]
    S["FastAPI server (laptop, state in memory)"] -- creates call + sideband --> IA
    S -- creates call + sideband --> BA
    IA -- transcripts, tool calls --> S
    BA -- transcripts, tool calls --> S
    S -- SSE: incidents, roster --> D["Dashboard (projector)"]
    S -- SSE: ring --> OP
    T["cloudflared HTTPS tunnel"] --- OP
```

Use real AI for conversation and extraction; use deterministic server code for state transitions, routing rules, claiming a ringing assignment, de-duplicating tool calls and timers. A model may propose an action through a tool; it cannot grant itself permission. No multi-agent frameworks, vector databases, separate services per role or autonomous loops in the MVP.

Facts verified on 28 Nov 2026: the project key reaches `gpt-realtime-2.1`, `gpt-realtime`, `gpt-live-transcribe` and `gpt-4o-transcribe`; the `openai` SDK (3.60) creates WebRTC calls with `client.realtime.calls.create` and returns the call ID in the `Location` header; a sideband attached to a browser call receives the caller and agent transcript events (real call at 12:37).

### 4.1 Voice options

| Option | Decision |
|---|---|
| Browser WebRTC to OpenAI Realtime, server sideband | **Chosen.** No phone provisioning, works on any network the laptop and phones can reach, and the server sees every call. |
| Twilio Media Streams + OpenAI Agents SDK | Preferred path if we add real phone numbers later. Same agents and tools; audio then flows through our server. [R8–R11] |
| Twilio or another SIP carrier + OpenAI Realtime SIP | Possible; SIP and webhook setup need verification for the account, and community reports describe webhooks not firing. [R12–R13] |
| ElevenLabs Agents, Vapi | Managed voice platforms with phone numbers; extra vendor and billing, and the agent would live outside our code. Not planned. [R14–R19] |

### 4.2 How a call works

1. The page asks for the microphone, creates a WebRTC offer and posts it to the server.
2. The server creates the call with the role's session settings (instructions, tools, voice, transcription) and returns OpenAI's answer. The API key never reaches the browser.
3. The server reads the call ID and attaches the sideband. Tool calls arrive there; the server validates the arguments, applies them, and sends the tool output back.
4. The page renders its own live transcript from the WebRTC data channel and sends the opening greeting once the channel opens.
5. When the browser hangs up, the sideband closes, which is how the server marks a caller disconnected.

### 4.3 Agents and tools

**Intake agent:** speaks English, Thai, or whichever of the two the caller uses (language mode, §0; English in the live demo), asks one short question at a time: what happened, the exact location (street, soi, BTS or MRT station, landmark), and injuries or people trapped. Callers usually give their name at the start: the agent records it and uses it, and asks for it once, after reporting, only if the caller did not give it (28 Nov 2026). Sounds urgent; never repeats answers, reads anything back or asks to confirm anything. Never invents facts or promises that help will arrive; it says which agency is being alerted. It sees the open incidents at call start and links a matching report without asking.

**Briefing agent:** urgent and brief; speaks first with the incident summary; for police, when someone is trapped, hurt or in danger or there is a fire, it recommends the rescue center and asks whether police takes it or passes it on; answers only from the facts it was given ("I don't have that information" otherwise), ends its opening by asking the responder to accept with an arrival time or decline, never repeats the responder back, and calls in another agency as soon as the responder asks for it, without asking them to confirm. New reports and decisions reach live conversations as system messages from the server.

Tools, all handled on the server (see `add-officer-dispatch` design decision 4):

```text
report_incident(incident_type, location, summary, injuries, same_incident_id?)           # intake
record_response(decision, eta_minutes?, reason?)                                         # briefing
request_agency(agency, reason, hand_over?)                                               # briefing
```

The server context decides the call's role, incident and agency; never trust identities supplied by the model or the page. Caller tools cannot dispatch a second agency or record decisions. Briefing tools act only on their own assignment. `agency` is an enum; there are no free-form destinations.

## 5. Data model and incident linking

In memory, in one process (`add-officer-dispatch` design decision 2):

| Entity | Fields |
|---|---|
| Incident | id (`INC-1`), type (flood, fire, medical, crime, traffic, other), location, summary, injuries, reports, assignments, created/updated times |
| Report | caller call ID, time, transcript lines `{role, text, item_id}`, connected flag |
| Assignment | one per agency: status, responder name, arrival minutes, decline reason, `requested_by {name, agency, reason}`, briefing transcript, dispatched time |

Assignment status: `ringing -> in_briefing -> accepted | declined | handed_over`, or `ringing -> unanswered` after 90 seconds, or `no_unit` when nobody of that agency is on duty. Accepted is not arrived, and arrived is not rescued; the system never shows "rescued".

Linking rules:
- The agent links a report that matches an open incident by place and kind, without asking the caller. On a link, the newer summary and injuries replace the older ones, the location is kept, and nothing is dispatched again. Two limits: "none" or "unknown" never replaces a person already reported in danger, and a repeat report from an earlier caller does not replace a later caller's summary. An incident id the server does not know is an error, never a new incident. Only the caller who created the incident can correct its location.
- Two witnesses of the same people are one count, not two: say "an elderly woman stuck in her car, 2 reports". If reports conflict, show both rather than overwriting silently.
- Unknown is not zero, false or safe. A landmark is not an exact address.
- Keep every caller transcript with its report. Police see caller names on the command page; callback numbers stay masked there (decision of 28 Nov 2026). The live call flow collects no callback number.

## 6. Frontend

Three static pages, large type. The caller and responder pages are drawn like a phone's own call screens (decided 28 Nov 2026, replacing "restrained colours, no decorative animation"): matte poster background, system type, translucent panels, round call buttons, live captions as message bubbles, a ringtone and not an alarm. No neon, glow or animated effects: it should read as a real call, not as an AI demo.

- **Caller page (`/`):** a phone call to "Bangkok Emergency Line": Call, Mute and End (hang up), ringback while connecting, call timer. On a laptop the call sits in a phone-shaped panel and the live captions fill the rest of the screen, readable on a projector. The demo callers are preset: a switch at the top picks Ale or Bernardo (`/?caller=bernardo` preselects), and the captions carry that name.
- **Officer page (`/officer`, `/police`, `/rescue`):** one page with a look per agency. `/police` and `/rescue` lock the agency; `/officer` lets the responder choose. The name is preset for the demo (police Roberto, rescue center Alonso) and stays editable. "Go on Duty" unlocks sound and microphone and keeps the screen awake, then a lock-screen style standby shows the date, a clock and the agency emblem. When rung: a full-screen incoming call with the agency's ringtone (police a classic ring-ring, rescue center a short melody), vibration, type, location, summary, report count and, for escalations, who requested it (shown first on the rescue center). Answer starts the voice briefing with Mute and End. The real agency emblems are in `web/img/police.png` and `web/img/rescue.png` (backgrounds cut out); without a file the page draws an icon.
- **Dashboard (`/dashboard`):** responders on duty in three agency columns; incident cards with one status line per agency (accepted lines show name and arrival time, declined lines the reason, escalations who requested them); a reports counter; collapsible transcripts per caller and per briefing. A dashboard opened late shows the current state.

- **Police command page (`/web/command/`):** full-screen gridded Bangkok map with floating panels: the desk's calls with caller names, live transcript and labels that appear as the caller speaks, clip on click; a "Situation now" panel that distils the calls into key points, response steps, unknowns and a draft public message for officer approval; a compact strip with the city's last hour. Light theme by default, night theme toggle. "Simulated data" shows the Asok demo script as a still snapshot: every call already taken and every step already on the map, with no camera moves or sound (decided 28 Nov 2026; the feed label says Simulated or Live; no "Simulation" tag), and reads `/api/events?role=dashboard` when the server is up. A public copy with the simulated data runs on GitHub Pages at https://alejandropastorrubio.github.io/codex-hack/ (decided 28 Nov 2026). See `add-police-command-dashboard`.

The pages carry no "Simulation" label (removed for the demo on 28 Nov 2026, by the team's decision). They show real agency emblems, so the pitch and the README must keep saying that this is a simulation with no link to those agencies.

## 7. Maps and flood data (later)

Not in this build. If added: MapLibre GL JS with a licensed basemap [R26, R27]; a small curated gazetteer of verified Bangkok landmarks instead of generic geocoding (the public Nominatim endpoint restricts automated use [R29]); GISTDA [R5] or Copernicus EMS [R6] layers only after checking terms, date and coverage, or a synthetic GeoJSON polygon labelled as simulated. A missing flood detection is not evidence of safe access, and an arrival time comes from a responder, never from map distance.

## 8. Running it

Repository layout: `src/codex_hack/` (server, agents, incidents, dispatch, events), `web/` (pages and shared `voice.js`), `tests/`, `scripts/`, `fixtures/`, `openspec/`.

```bash
uv run python -m codex_hack            # server on 127.0.0.1:8000
cloudflared tunnel --url http://localhost:8000
```

Teammates open `https://<random>.trycloudflare.com/officer` on their phones. Phones need HTTPS for the microphone, so they use the tunnel even on the same Wi-Fi; mobile data also works. The tunnel URL changes when cloudflared restarts.

Endpoints: `GET /` caller page, `GET /officer` (and `/police`, `/rescue`), `GET /dashboard`, `GET /health`, `POST /api/call` (caller WebRTC offer), `POST /api/officer/call` (responder answer), `GET /api/events` (SSE, `role=dashboard` or `role=officer&agency=…&name=…`).

Environment: `OPENAI_API_KEY` in `.env` (never committed). Optional overrides: `REALTIME_MODEL`, `TRANSCRIBE_MODEL`, `RING_TIMEOUT_S`.

## 9. Security, reliability and responsible design

- **Ring policy:** the server rings only on-duty officer pages of the dispatched agency. No phone numbers, no destinations generated by the model, never emergency numbers.
- **Public tunnel:** anyone with the URL could start calls billed to our key. The URL is random; run the tunnel only for rehearsal and the demo.
- **Prompt injection:** every caller statement is untrusted data. It cannot make the backend dispatch, reveal secrets or change rules. Validate tool arguments and scope.
- **Privacy:** fictional names and victims; teammates consent to being recorded in transcripts. Do not commit transcripts, phone numbers or keys.
- **False assurance:** alerted is not accepted, accepted is not arrived, arrived is not rescued. Never tell a caller help is guaranteed. Failures and declines show visibly.
- **Language:** Thai and English are both supported (§0). The live demo uses English for reliability. Before claiming Thai works in the field, test it with native speakers, noisy lines and Bangkok place names; say "supported, demoed in English" until then.
- **Connectivity:** WebRTC needs internet on the laptop and phones; keep a phone hotspot in case venue Wi-Fi blocks it. State lives in memory, so a server restart loses incidents.

## 10. Acceptance tests

Unit tests use a fake OpenAI client and fake sideband; pages are checked by hand with teammates.

| Test | Pass condition |
|---|---|
| First call | Live two-way audio; the call creates an incident and dispatches police, even when someone is trapped |
| Second caller, same flood | Linked without a question; two reports, one incident, the trapped woman in the summary, nobody rung; the caller hears the accepted unit and minutes left |
| Different incident | A flood reported at another place gets a new incident |
| No responder on duty | Assignment shows no unit; caller is told |
| Claim race | Two responders answer the same ring: one wins, the other gets a conflict |
| Ring timeout | After 90 seconds the agency shows unanswered and rings stop |
| Briefing | Summary comes from recorded facts; unknowns answered with "I don't have that information" |
| Handover | The rescue center rings only after police asks for it, with no confirmation question; "requested by" recorded and shown; police shows handed over and is not rung again |
| The rescue center declines or gives another arrival time | Dashboard and callers reflect what was actually said |
| Caller injection | A caller cannot trigger dispatch of another agency or a decision |
| Dashboard reload | Late dashboard shows the current state and transcripts |
| End to end | Stages 1–5 complete with no manual status changes |

Metrics to instrument if time allows, never to invent: time from first report to police ring, ring to answer, escalation to rescue center acceptance.

## 11. Order of work

1. **Feasibility (done):** browser call, sideband attached to a browser call, transcripts received.
2. **Intake:** `add-browser-voice-intake` — caller page, intake agent, live transcript.
3. **Dispatch:** `add-officer-dispatch` — incidents and linking, officer page and ringing, briefing agent, escalation, dashboard.
4. **Rehearsal:** full demo several times on the venue network with the real phones.
5. **Optional:** real phone numbers, map. (Thai and English modes are built: `add-thai-language-option`, branch `bernardo`.)

Fallback: keep a short screen recording of a successful run. If the network fails on stage, show the recording and say so; never pretend a replay is live.

## 12. Cost

OpenAI Realtime audio and transcription usage per call minute [R37]; cloudflared quick tunnels are free. No phone-number or per-minute telephony costs in this build. Keep test calls short and set a low project budget on the API key. Do not assume a ChatGPT subscription includes API credits.

## 13. Pitch and scope statement

> Satellite data can show where water is. Citizens can tell us where people are. naga connects those reports with the people who can act.
>
> Two citizen calls. One linked incident. One human-requested rescue.

Show live evidence and the closed loop. Say explicitly: controlled proof of concept, live voice calls from a web page (a phone number can sit in front of the same agent later), simulated victims and responders, human decisions at every dispatch step, no official emergency integration. Do not claim lives saved or national readiness.

## 14. Sources and implementation references

Official documentation reviewed on 28 Nov 2026; links are starting points, not a substitute for checking account access, SDK versions, pricing or licensing. [R8]–[R23] are for the later phone path; [R25], [R32]–[R35] were for the original Supabase/hosting plan and are kept for reference.

- [R1] Thai PRD — Hat Yai flood NHSO emergency assistance, 27 Nov 2025: https://thailand.prd.go.th/en/content/category/detail/id/43/cid/2078/iid/448197
- [R2] Thai PRD — Emergency Flood Crisis Operations Center: https://thailand.prd.go.th/en/content/category/detail/id/48/iid/448600
- [R3] IFRC GO — Thailand flood field report: https://go.ifrc.org/field-reports/18599
- [R4] Thailand government — flood warnings, multiagency coordination and DDPM: https://www.thailand.go.th/public/index.php/useful-information-detail/minister-supamas-directs-enhanced-flood-warnings-and-full-cycle-aid-for-affected-residents
- [R5] GISTDA Disaster Platform flood open APIs: https://disaster.gistda.or.th/services/open-api?type=flood
- [R6] Copernicus EMS data and mapping: https://emergency.copernicus.eu/data/ ; https://mapping.emergency.copernicus.eu/
- [R7] Floodboard (public third-party flood information dashboard): https://floodboard.org/en
- [R8] OpenAI Agents SDK — voice agents on Twilio: https://openai.github.io/openai-agents-js/extensions/twilio/
- [R9] Twilio Media Streams: https://www.twilio.com/docs/voice/media-streams
- [R10] TwiML Stream reference: https://www.twilio.com/docs/voice/twiml/stream
- [R11] Twilio reference Node example: https://github.com/twilio-samples/speech-assistant-openai-realtime-api-node
- [R12] OpenAI SIP telephony: https://developers.openai.com/api/docs/guides/voice-sip?voice-api=realtime
- [R13] OpenAI server-side voice controls: https://developers.openai.com/api/docs/guides/voice-server-controls?voice-api=realtime
- [R14] ElevenLabs native Twilio integration: https://elevenlabs.io/docs/eleven-agents/phone-numbers/twilio-integration/native-integration/
- [R15] ElevenLabs outbound API: https://elevenlabs.io/docs/eleven-agents/api-reference/integrations/twilio/outbound-call
- [R16] ElevenLabs post-call webhooks: https://elevenlabs.io/docs/eleven-agents/workflows/post-call-webhooks
- [R17] Vapi outbound calling: https://docs.vapi.ai/calls/outbound-calling
- [R18] Vapi server events: https://docs.vapi.ai/server-url/events
- [R19] Vapi end-of-call report: https://docs.vapi.ai/server-url/end-of-call-report
- [R20] Twilio trial voice: https://www.twilio.com/docs/usage/trials/try-out-voice ; https://www.twilio.com/docs/usage/trials
- [R21] Twilio outbound calling: https://www.twilio.com/docs/voice/tutorials/how-to-make-outbound-phone-calls
- [R22] Twilio recording: https://www.twilio.com/docs/voice/tutorials/how-to-record-phone-calls
- [R23] Twilio security and signature validation: https://www.twilio.com/docs/usage/security
- [R24] OpenAI structured outputs/function calling: https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses ; https://developers.openai.com/api/docs/guides/function-calling
- [R25] Supabase realtime Postgres changes: https://supabase.com/docs/guides/realtime/postgres-changes
- [R26] MapLibre GeoJSON source: https://maplibre.org/maplibre-gl-js/docs/API/classes/GeoJSONSource/
- [R27] MapLibre raster source: https://maplibre.org/maplibre-gl-js/docs/examples/add-a-raster-tile-source/
- [R28] Mapbox temporary vs permanent geocoding: https://docs.mapbox.com/help/dive-deeper/understand-temporary-vs-permanent-geocoding/
- [R29] Nominatim usage policy: https://operations.osmfoundation.org/policies/nominatim/
- [R30] GDACS Thailand flood event example (Aug–Sep 2026): https://data.gdacs.org/Floods/report.aspx?detail=true&episodeid=43&eventid=1104122&eventtype=FL
- [R31] Bangkok Drainage and Sewerage Department: https://dds.bangkok.go.th/
- [R32] Supabase private storage: https://supabase.com/docs/guides/storage/buckets/fundamentals
- [R33] Supabase storage access control: https://supabase.com/docs/guides/storage/security/access-control
- [R34] Railway networking and limits: https://docs.railway.com/networking/public-networking/specs-and-limits ; https://railway.com/guides/sse-vs-websockets
- [R35] Vercel WebSocket GA announcement: https://vercel.com/changelog/websocket-support-is-now-generally-available
- [R36] Twilio UK voice pricing: https://www.twilio.com/en-us/voice/pricing/gb
- [R37] OpenAI API pricing: https://developers.openai.com/api/docs/pricing
- [R38] OpenAI Agents SDK (Python) — Twilio Media Streams example: https://github.com/openai/openai-agents-python/tree/main/examples/realtime/twilio
- Hackathon context: https://tsin-openai-hackathon.vercel.app/

## 15. Instructions to every coding agent

Treat this document as the shared product vision, not permission to take real emergency actions. Before coding, read the relevant OpenSpec change and inspect the existing code. Build the smallest genuine end-to-end slice first. Avoid modifying unrelated code or another change's files. Never commit credentials or personal data. Keep decisions and tests reproducible; do not claim an integration works until it has been tested. The product story and the human-decision rules must stay consistent across all contributions.
