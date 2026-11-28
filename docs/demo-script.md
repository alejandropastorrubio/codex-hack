# FloodLink demo script

Follows the stages in [floodlink-context.md §3](floodlink-context.md). **Everything is simulated:** the callers, the people trapped, the demo buildings and the rescue unit are fictional, and every phone is a consenting team member's test phone. English only, for reliability (context §9).

| Role | Who | Phone |
|---|---|---|
| Caller A, "Somchai" | teammate | calls the FloodLink test number, on speaker |
| Caller B, "Malee" | teammate | calls the FloodLink test number, unmuted halfway |
| Command officer | teammate | receives the agent's briefing call, on speaker |
| Water Rescue 01 | teammate (or the officer, reused) | receives the agent's rescue request, on speaker |
| Presenter / dashboard | teammate | narrates, drives the dashboard |
| FloodLink AI | the system | answers both calls, briefs the officer, calls the unit only after approval |

**The story in one line:** two citizen calls, one consolidated incident (three trapped, not six), one human-approved rescue request, one confirmed ETA.

---

## Run of show (target 2:30–3:00)

| Time | Stage | On stage | Dashboard |
|---|---|---|---|
| 0:00–0:15 | 0 | Hook: "Satellites show where the water is. Citizens know where the people are." | Empty Bangkok map, DEMO MODE label |
| 0:15–0:50 | 1 | **Caller A on speaker**, full call | Live transcript. Blue pin at Demo Building A. INC-001: 3 trapped, elderly person, **urgent review** |
| ~0:35 | 2 | Caller B dials quietly while A answers "who is trapped" | Second live transcript starts |
| 0:50–1:10 | 2 | **Unmute Caller B** from the road question to the closing line. Pause 2 s, point at the pin | B's report **links** to INC-001: "2 reports", still **3 trapped** (not 6), "road blocked (caller 2)" appears, link reason shown |
| 1:10–1:50 | 3–4 | **Agent calls the officer**, on speaker. Officer approves | Status: awaiting approval, then approved (Water Rescue 01) |
| 1:50–2:25 | 5 | **Agent calls Water Rescue 01**, on speaker | Status: contacting the unit, then accepted, boat, ETA 8 min (as the responder said it) |
| 2:25–2:40 | | Freeze: "2 calls → 1 incident → 1 approved rescue request" | Counters |

**Rehearse this:**
- **Caller B's timing:** B's report must reach the system after A's. A ~15 s gap is safe. If B arrives first, B opens the incident and A links to it, so the demo still works but the narration flips.
- **The officer briefing** is read when the officer picks up, so B's details are already in it.

---

## 1. The intake agent's script (both callers)

Location and danger first, then people, the road, and the name last (context §4.3). The agent never says help is on the way.

| Step | Agent says |
|---|---|
| Greeting + where/danger | "FloodLink, this is an AI assistant on a simulated flood line. Where are you, and is anyone in danger right now?" |
| People | "Is anyone trapped or hurt? How many people?" |
| Road | "Can a vehicle get to the building, or is the road blocked?" |
| Name + callback | "Can I have your name, and can we call you back on this number?" |
| Read-back | "Let me confirm: {place}, {people}, {other details}. Is that right?" |
| Close: new incident, urgent | "Thank you. I've flagged this as urgent for the command operator right now. I can't tell you when help will arrive. Move to the highest floor you can and stay out of the water. This is a simulated line; in a real emergency, call 1784." |
| Close: linked to an existing incident | "Thank you. Another caller has already reported this building, so I've added what you told me to the same report: {new detail}. It's already flagged as urgent for the command operator. Please don't go into the water yourself." |
| Close: not urgent | "Thank you, I've logged this for the command operator. If anyone becomes trapped or hurt, call back straight away." |

**Which closing line:** the agent calls `ingest(...)` as soon as the place and danger are known, then again with the full answers before closing. The result gives `status` (`new` or `linked`) and `priority` (`urgent_review` or `review`). For {new detail}, use what this caller added that the first caller didn't: the blocked road in the demo.

---

## 2. What the callers say

### Caller A: "Somchai" (on speaker)

| Agent asks | Caller A says |
|---|---|
| Where, danger | "I'm at Demo Building A, near Wat Arun. The water is rising fast and the ground floor is flooded." |
| People | "Three people are trapped upstairs, including an elderly woman." |
| Road | "I'm not sure." |
| Name | "Somchai. Yes." |
| Read-back: "Demo Building A near Wat Arun, three people trapped upstairs including an elderly woman, water rising fast. Is that right?" | "Yes." |

→ **Close: new incident, urgent.** Blue pin, INC-001, urgent review. The road stays *unknown*, not "open".

### Caller B: "Malee" (unmuted from "Road")

| Agent asks | Caller B says |
|---|---|
| Where, danger | "I'm looking at the same building, Demo Building A by Wat Arun." |
| People | "I can see three people upstairs at the window." |
| Road | "The main road is flooded and blocked. Cars can't get in." |
| Name | "Malee. Yes." |
| Read-back: "Demo Building A by Wat Arun, three people upstairs, main road flooded and blocked. Is that right?" | "Yes." |

→ **Close: linked**, live: "Thank you. Another caller has already reported this building, so I've added what you told me to the same report: the main road is blocked. It's already flagged as urgent for the command operator. Please don't go into the water yourself."

The system links the calls because both name the same building, both are floods, and they are a minute apart. It does **not** add up 3 + 3: the incident shows "3 reported trapped, 2 reports".

---

## 3. The agent calls the command officer (stages 3–4)

| Step | Agent says |
|---|---|
| Opening | "Hello, this is the FloodLink AI assistant, on a simulated exercise. I have an urgent incident for your review." |
| Briefing (generated by the system, word for word) | "Two callers report three people trapped at Demo Building A near Wat Arun. Caller one reports an elderly person and the ground floor is flooded. Caller two reports blocked road access. First report two minutes ago. Location is the building the callers named; it is not verified on site. Recommend a water-rescue unit. Incident INC-001 is on your dashboard." |
| Ask | "The registered water-rescue unit is Water Rescue 01. Do you approve contacting them for incident INC-001?" |
| Read-back of the approval | "To confirm: you approve contacting Water Rescue 01 for incident INC-001. Correct?" |
| After "yes" | "Recorded. I'll call Water Rescue 01 now and show their answer on the dashboard." |
| If declined | "Understood, no unit will be contacted. INC-001 stays on your dashboard for review." |

The live briefing says "one minute" or "two minutes", depending on timing. The unit name comes from the registered units list, never from the model.

### What we say as the command officer

| Officer says | What the system does |
|---|---|
| "Copy. Approve contacting Water Rescue 01 for this incident." | Agent reads the approval back |
| "Yes, confirmed." | Approval recorded for INC-001 (this version), Water Rescue 01. Status → approved |

---

## 4. The agent calls Water Rescue 01 (stage 5)

| Step | Agent says |
|---|---|
| Opening | "Hello, this is the FloodLink AI assistant, on a simulated exercise. Command has authorised a rescue request for incident INC-001." |
| Situation | "Three people are reported trapped upstairs at Demo Building A near Wat Arun, including an elderly person. One caller reports the main road is blocked by flood water; that is not verified." |
| Ask | "Can your unit respond with a boat, and what is your ETA?" |
| Confirm back | "Confirming: Water Rescue 01 can respond, with a boat, ETA {minutes} minutes. I'll put that on the dashboard. Thank you." |
| If declined | "Understood, you can't respond. I'll tell command straight away." |

### What we say as Water Rescue 01

| Responder says | What the system does |
|---|---|
| "Is the road open?" | Agent: "One caller reports the main road is flooded and blocked. That isn't verified." |
| "Yes, Water Rescue 01 can respond. We'll bring a boat. ETA about eight minutes." | Status → accepted, boat, ETA 8 min, from the responder's own words |
| "Thanks." | Call ends. The status stays *accepted*, never "rescued" |

**Unscripted on purpose (context §3):** the responder may say 12 minutes instead of 8, or decline. The dashboard must show whatever was actually said.

---

## What the system pulls out of each call

| Call | Hazard (pin) | Location | Trapped | Other facts (credited) | Incident |
|---|---|---|---|---|---|
| A | flood (blue) | Demo Building A, building-level, simulated | 3 | elderly person; ground floor flooded; water rising (danger) | INC-001 (new, urgent review) |
| B | flood (blue) | Demo Building A, building-level, simulated | 3 | road blocked | INC-001 (linked: same building, 1 min later) |

Rehearsal check (not on stage): a third call from "Demo Building B", about 190 m away, opens its own incident: "a different building". Run `uv run python scripts/replay_demo.py --offline` to see all three.

---

## Hardest Q&A questions

1. **"Do you wait for more calls before alerting? Isn't that a delay?"**
   No. The first call is already flagged urgent and can trigger the officer briefing straight away. Later callers update the same incident, and the briefing is read when the officer picks up, so it is always current.
2. **"What if two different emergencies get merged, or one gets split?"**
   The system only links automatically when callers name the same building, for the same hazard, within an hour. If they are just nearby, it opens a second incident marked "possible duplicate" and the officer decides, with one click to merge. Every caller's words and the reason for each decision stay visible.
3. **"Why not let the AI do everything?"**
   The AI does what it is good at: understanding messy speech and pulling out facts, with the caller's exact words as evidence. Plain code does what must never go wrong: it links reports, never adds counts together, and keeps the approval gate. The AI cannot approve or dispatch, and it never invents a unit or an ETA.
4. **"Would people in Thailand talk to an English robot?"**
   The demo is in English for reliability. Thai intake is the obvious next step, and the extraction already understands Thai phrases and numbers. But it must be tested with native speakers and noisy lines before anyone claims it works. FloodLink is overflow for a command centre, not a replacement for 1784 or other official lines.
