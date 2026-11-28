# naga pitch script

The finalist pitch is **3 minutes, then 2 minutes of questions** ([hackathon.md](hackathon.md)). It is scored 20% each on real-world impact, innovation, use of Codex, technical implementation, and pitch and communication. Our track judges are urban designers and architects, so they will ask who uses this in a Thai city, not only how it works.

This file has five parts:
1. the spoken script with timings;
2. the deck, slide by slide, covering the seven submission items;
3. Q&A answers;
4. how each part was built, as background for questions;
5. the checklist for before we go on.

Every claim here can be checked in the repo. Things we must not claim are listed at the end.

---

## 1. The spoken script (3:00), two speakers

**Speakers:**
- **Bernardo** says why it matters: the hook, the problem, the solution and the close.
- **Speaker 2** says what it is and how it's built: the demo narration, the architecture and Codex.

**Demo roles** (the pages are preset to these names, and the agents will say them):
- **Ale** and **Bernardo** call from the laptop (`/`). Bernardo makes the second call during the demo.
- **Roberto** is police (`/police`) and **Alonso** is the rescue center (`/rescue`), each on a phone with earphones.

About 280 spoken words plus a 70 s live demo. Every number has a source in the table below. **Bold** = stress it.

### 0:00 · Bernardo · Hook: Hat Yai

> A year ago, **Hat Yai went under water**. More than **160 people died** across the south. At the height of the flood, about **77,000 people** asked the authorities for help on social media. **Only 16,000 were evacuated.** One mother, bitten by a snake, **waited 32 hours** for rescue.

### 0:18 · Bernardo · Bangkok, and the problem

> Two months ago it was **Bangkok**: around **700,000 people** affected, and calls to the **1669** emergency line more than doubled, to **over 7,200 a day**. People do call. The problem is that **twenty people call about the same street**, each with half the story, and the one detail that matters, **someone is trapped**, gets lost.

### 0:39 · Bernardo · The solution

> So we built **naga**, named after the river guardian of Thai legend. An AI call-taker answers every caller, **links calls about the same flood into one incident**, and **briefs police and rescue by voice**, on their own phones. People make every decision. Let us show you.

### 0:55 · Speaker 2 · Live demo (70 s, dashboard on the projector)

| On stage | Speaker 2, in the gap |
|---|---|
| **Ale** calls: "Asok junction is flooded, knee-high, cars stalling. Nobody's hurt." The agent says police is being alerted. | "One incident. Every new incident goes to police first." |
| **Roberto** is briefed, then says: "This needs a boat. Pass it to the rescue center." | "The handover is recorded: who, why and when." |
| **Alonso** hears "Roberto from police passed this to you", and says: "Accept. Five minutes." | "The first caller, still on the line, just heard that." |
| **Bernardo** calls: "The water's rising at Asok, an elderly woman is stuck in her car." The agent links it without asking: "This is already reported. Alonso from the rescue center is on the way, about four minutes." | "Linked. Nobody was rung twice, and the trapped woman is on the same incident." |

Running long? Roberto skips any questions and hands over at once. If a call stalls, play the backup video and keep talking.

### 2:05 · Speaker 2 · How it's built

> Each phone talks to **OpenAI Realtime** over WebRTC. The API key never leaves our **FastAPI** server, which listens to every call through a **sideband**. **Every decision is plain code, not the model**: routing, linking, timeouts and status. **103 automated tests**, in English and Thai.

### 2:22 · Speaker 2 · Use of Codex

> We built **spec-first**. Every feature began as an OpenSpec proposal, and Codex and Claude Code worked from the same rules. **Codex built our Flood Atlas**: it verified the Hat Yai satellite flood data, calculated the flooded area by district, and tested the map. Every step is logged in the repo.

### 2:42 · Bernardo · Close

> In 2011, floods killed **more than 800 people** in Thailand. They will come again. Next: a real phone number, more agencies, and live flood maps. **One incident, many voices, nobody counted twice.** This is naga.

### Facts and sources

| Number | What | Source |
|---|---|---|
| 160+ | Killed in the southern Thailand floods across nine provinces; at least 110 in Songkhla, where Hat Yai is | [ABC News, 30 Nov 2025](https://www.abc.net.au/news/2025-11-30/thailand-floods-death-toll-rises/106082418) (Health Ministry estimate) |
| 77,000 / 16,000 | People who asked the authorities for help via social media at the height of the floods / people evacuated | [ABC News, 30 Nov 2025](https://www.abc.net.au/news/2025-11-30/thailand-floods-death-toll-rises/106082418) ("according to authorities") |
| 32 hours | A snake-bitten mother's wait for rescue | [South China Morning Post, Nov 2025](https://www.scmp.com/week-asia/people/article/3334471/thai-flood-victim-bitten-deadly-snake-waits-32-hours-rescue) |
| Thousands | Calls to one Hat Yai volunteer rescue group over three days | [Al Jazeera, 26 Nov 2025](https://www.aljazeera.com/news/2025/11/26/southern-thailand-floods-kill-13-leave-thousands-stranded) |
| 700,000 | People affected by the Bangkok floods; the BMA took calls for help on 1669 and 1555 | [Bangkok Post, 28 Sep 2026](https://www.bangkokpost.com/thailand/general/3327445/700000-suffering-under-bangkok-floods) |
| 7,200 a day | Calls to the 1669 emergency medical line during the Bangkok floods, against about 3,000 normally | [Khaosod English, 28 Sep 2026](https://www.khaosodenglish.com/news/2026/09/28/bangkok-floods-affect-700000-people-as-eight-districts-remain-flooded/) (single source) |
| 815 | Deaths in the 2011 Thailand floods (Thai government); the World Bank assessment gives more than 680, so the script says "more than 800" | [2011 Thailand floods](https://en.wikipedia.org/wiki/2011_Thailand_floods), [World Bank rapid assessment](https://www.preventionweb.net/quick/69697) |
| US$46.5 bn | Damage and losses from the 2011 floods | [World Bank rapid assessment](https://www.preventionweb.net/quick/69697) |

---

## 2. Deck (the judges read it first, to pick the top 5)

The seven submission items are marked ①–⑦.

| # | Slide | Content | Covers |
|---|---|---|---|
| 1 | **naga** | Logo, "From a citizen's voice to a coordinated rescue.", team names, track | |
| 2 | **The problem** | Many calls, one street, partial details. Reports reach authorities in pieces; someone must work out what, where, who is in danger and which agency goes. Context: the Hat Yai flood hotline (Thai PRD, 27 Nov 2025) | ① |
| 3 | **Who it's for** | Resident (voice, nothing to install), command-centre officer (merge without double counting), police and rescue responders (facts in seconds, on their own phone) | ② |
| 4 | **The loop** | Caller → AI call-taker → one incident → police briefed by voice → handover to the rescue center → accept with minutes → caller hears it → a second caller is linked, nobody rung twice. "People decide. AI collects, links, briefs." | ③ |
| 5 | **It works** | Screenshots: caller page, police phone ringing, dashboard card with 2 reports and "handed over → accepted, 5 min", command map | ④ |
| 6 | **Architecture** | The README's architecture diagram: browsers ↔ OpenAI Realtime (WebRTC), FastAPI + sideband, SSE to pages, cloudflared to phones. Stack line: Python 3.12, FastAPI, OpenAI Realtime `gpt-realtime-2.1`, `gpt-live-transcribe`, MapLibre, 103 tests | ④ |
| 7 | **How we built it** | Spec-first with OpenSpec: 5 changes on `main`, plus the Atlas's own on its branch. AGENTS.md shared by Codex and Claude Code. Codex: the Flood Atlas, from data checks to tested map. Live test against the real API: 6 problems found and fixed | ⑤ |
| 8 | **Impact** | One incident, many voices. The facts travel with the alert. Callers aren't left guessing. Every decision is recorded. "We haven't measured response times. These are the metrics for a pilot: first report → ring, ring → answer, handover → accept." | ⑥ |
| 9 | **Scale** | The README's scalability table: memory → database; web page → phone number (Twilio Media Streams); 2 agencies → agencies as configuration; English on stage → Thai tested with native speakers; no flood layer → GISTDA open APIs. Cost follows call minutes | ⑦ |
| 10 | **Safety** | A simulation. Never calls real numbers. Never invents a unit, an arrival time or "rescued". Not affiliated with any agency | |

---

## 3. Q&A (2 minutes: short answers, then stop)

| Question | Answer |
|---|---|
| **How does it know two calls are the same incident?** | When a call starts, the agent sees the open incidents. If the caller describes the same kind of emergency at the same place, it links the call without asking and tells them it is already reported. A different place or kind becomes a new incident. Each caller's report and transcript is kept. |
| **Can the AI dispatch on its own?** | No. Every new incident goes to police by a fixed rule in code. The rescue center is rung only when a responder passes the incident on or asks for it, and the server records who, why and when. An acceptance needs the minutes the responder actually said. |
| **Why doesn't it ask the officer to confirm?** | Speed. We first built a confirmation step, then removed it after rehearsal. The officer's words are the decision, and every request is recorded, so it can be audited afterwards. |
| **What if it mishears the location?** | It accepts a road, soi, junction, BTS or MRT station or landmark, and asks again only if the place is vague. It never reads it back, to save time. If the caller corrects it, the incident is updated, and a responder being briefed hears the correction. The briefing answers only from the callers' words; otherwise it says "I don't have that information." |
| **Does it work in Thai?** | Yes: English, Thai, or both, following the speaker. Incidents are stored in English so every responder can read them, and transcripts keep the language spoken. We demo in English for reliability. Next step: test with native speakers on noisy lines. |
| **Who would use this in a Thai city?** *(urban design judges)* | A city command centre, such as the BMA's in Bangkok, or DDPM during a flood, as an overflow layer beside 191 and 199, not a replacement. It speaks the city's own location language: sois, junctions, BTS stations, landmarks. The command map groups calls on a lettered grid so officers can see where calls concentrate. |
| **How is this different from hotlines, LINE or satellite flood maps?** | Those exist and are valuable. Maps show where the water is. naga connects what people say to the people who can act, and closes the loop: the caller hears when a unit accepts, and a second caller is linked rather than dispatched twice. That's our positioning; we haven't run a novelty search. |
| **What does it cost and how does it scale?** | Cost follows call minutes (Realtime audio and transcription). There is no telephony cost in this build. Today the state lives in memory in one process. The data model (incident, reports, one assignment per agency) is already separate from the voice transport, so it moves to a database and a phone number without changing the agents. |
| **What did Codex do, and what did other agents do?** | Be exact. Codex built the Flood Atlas: data verification, district area calculations, the map, browser tests and its OpenSpec proposal. The voice and dispatch core was built with Claude Code. Both worked from the same AGENTS.md and OpenSpec specs, which is how we kept two agents and four people on one design. |
| **Privacy?** | It's a simulation with consenting teammates and fictional victims. Callback numbers were removed from the call script. Demo clips on the command page are synthetic voices. |

---

## 4. How each part was built (background for questions)

| Part | What it does | How it is built | Where |
|---|---|---|---|
| **Caller page** | A voice call from the browser, drawn like a phone's own call screen | WebRTC: the browser's SDP offer goes to `POST /api/call`, and the server creates the Realtime call so the key stays server-side. Shared client in `web/voice.js` (microphone, data channel, live captions). Wake lock while the call is up | `web/call.html`, `web/voice.js` |
| **Intake agent** | Asks what, where, who is in danger, then the name; links or reports | OpenAI Realtime `gpt-realtime-2.1`, voice `marin`, transcription `gpt-live-transcribe` with Bangkok place-name keywords. One tool, `report_incident`. Up to five open incidents are put in its instructions for the linking question | `src/codex_hack/agent.py` |
| **Sideband** | The server's own connection to every call | One WebSocket per call ID: receives transcript lines and tool calls, and queues system messages so two responses never overlap. Retries the attach three times | `src/codex_hack/sideband.py` |
| **Incidents** | One incident, many reports, one assignment per agency | In-memory store. Each report keeps its caller's name, summary and transcript. Guards: only the first caller can move the location, a later caller's summary wins, and "none" never erases someone reported in danger | `src/codex_hack/incidents.py`, `server.py` |
| **Dispatch** | Rings an agency, first answer wins | Rings only if a responder of that agency is on duty, otherwise `no_unit`. Claim on answer, ring timeout (`RING_TIMEOUT_S`), release after a failed call setup | `src/codex_hack/dispatch.py` |
| **Responder phone** | Rings, then a voice briefing | Server-Sent Events push the ring. Answering opens a second Realtime call whose instructions hold only the incident's facts and every caller's transcript. Tools: `record_response` (accept with minutes, or decline) and `request_agency` (with `hand_over`). Survives iOS interruptions and app switches | `web/officer.html`, `src/codex_hack/briefing.py` |
| **Handover** | Police passes the incident to the rescue center | `request_agency(rescue, reason, hand_over=true)`: police becomes `handed_over` and is never rung again. The rescue center's briefing opens with who passed it on and why | `server.py`, `briefing.py` |
| **Closing the loop** | Callers hear the outcome | Accept, decline and timeout are sent to every caller still connected, as a "Dispatch update" their agent says straight away. A later caller hears who is on the way and the minutes left | `server.py` (`tell_callers`, `on_the_way`) |
| **Dispatch dashboard** | Every incident, agency line and conversation, live | SSE stream `/api/events?role=dashboard`; the roster of on-duty responders | `web/dashboard.html`, `src/codex_hack/events.py` |
| **Police command page** | Map of Bangkok with calls as they arrive | MapLibre, a lettered survey grid shaded by calls in the last hour, live labels from what callers say, a "Situation now" panel with a draft public message for the officer to approve. Replays the demo, or reads the live stream | `web/command/` |
| **Flood Atlas** (Codex) | Flood observations and flooded area by district, for Hat Yai | Leaflet map, verified EOS-RS flood snapshots, district boundaries, area ranking, offline replay, desktop and phone checks | branch `alonso/flood-atlas` |
| **Thai and English** | `en`, `th` or `both` | One setting (`FLOODLINK_LANGUAGE` or `?lang=th`) changes greetings, rules and transcription languages for both agents. Thai polite female call-taker register. Fields stay in English | `src/codex_hack/language.py` |
| **Brand** | naga, นาค | Space Mono wordmark outlined to SVG, water-drop full stop. 30 symbol options were drawn by separate agents and compared | `web/img/brand/` |
| **Process** | How four people and several agents kept one design | OpenSpec: 5 changes on `main` (and the Atlas's on its branch), each with proposal, design, tasks and spec deltas. Rules for every agent in `AGENTS.md`. A live test against the real API found 6 problems, all fixed and covered by tests | `openspec/changes/`, `docs/live-test-findings.md` |
| **Tests** | 103 automated tests | pytest with fakes for OpenAI and the sideband: intake, linking, handover, robustness, language and the findings fixes | `tests/` |

---

## 5. Before we go on (17:45 tech check)

- [ ] **Backup video.** Record the full flow once, about 75 s, on the projector laptop. If a call stalls on stage, play it and keep talking. The `demo/` folder is empty right now.
- [ ] `.env` has `OPENAI_API_KEY` and `RING_TIMEOUT_S=600`. Start the server, then the tunnel.
- [ ] Roberto (`/police`) and Alonso (`/rescue`) are on duty on their phones, with earphones, before the pitch starts. The dashboard shows both.
- [ ] Ale and Bernardo pick their names on the caller page.
- [ ] One full rehearsal against the clock. If over 3:00, cut Roberto's first exchange.
- [ ] Laptop sound is off for the responders' audio; the phones use earphones so they don't pick up the room.

## Do not claim

These come from [floodlink-context.md §2](floodlink-context.md) and the repo:
- **Response times:** no measured reduction, and no lives saved.
- **Partnerships:** no adoption, partnership or access to real dispatch systems.
- **Agency links:** no affiliation with the Royal Thai Police, any rescue service or the government.
- **Uniqueness:** don't say no one else does this. We have a positioning, not a novelty search.
- **77,000 is requests for help, not emergencies:** many were likely repeats, which is the problem naga links.
- **Codex scope:** don't say Codex built the voice and dispatch core. The logs on `main` say Claude Code did. Codex's work is the Flood Atlas, on the `alonso/flood-atlas` branch.
