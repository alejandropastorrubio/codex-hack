# FloodLink demo script: Asok junction

Rehearsal script for the flow in [floodlink-context.md §3](floodlink-context.md) and the `add-browser-voice-intake` and `add-officer-dispatch` specs. **Everything is simulated:** fictional callers and victims, teammates as responders, no real emergency numbers dialled. English only.

The agent lines below are what the specs require each agent to say. The exact wording lives in the session instructions (`src/codex_hack/agent.py` for intake, `src/codex_hack/briefing.py` for briefings). If those change, update this script.

| Role | Who | Device |
|---|---|---|
| Caller one | teammate | laptop call page (`/`) |
| Caller two | teammate (or the same one, second call) | laptop call page (`/`) |
| Police, "Somchai" | teammate | phone, officer page (`/officer`), earphones |
| Fire and rescue, "Niran" | teammate | phone, officer page (`/officer`), earphones |
| Presenter | teammate | dashboard (`/dashboard`) on the projector |

**The story in one line:** two calls become one linked incident, police is briefed by voice and asks fire for a boat, fire accepts with "5 minutes", and the dashboard shows every step.

---

## Run of show (target under 3:00)

| Time | Stage | On stage | Dashboard |
|---|---|---|---|
| 0:00–0:15 | 0 | Hook. Somchai (police) and Niran (fire) are already on duty | Somchai under police, Niran under fire. No incidents |
| 0:15–0:50 | 1 | **Caller one**, full call | INC-1: flood, Asok junction, no injuries, 1 report. Police: ringing. Somchai's phone rings |
| 0:50–1:25 | 2 | **Caller two.** The agent asks "Is this the flooding already reported at Asok junction?" and the caller says yes | Same card: 2 reports, summary now includes the elderly woman. No second dispatch. The ringing police card updates |
| 1:25–2:05 | 3 | **Somchai answers.** Briefed unprompted, asks how deep the water is, asks fire for a boat | Police: in briefing (Somchai). Fire: ringing, requested by Somchai, "need a rescue boat" |
| 2:05–2:35 | 4 | **Niran answers.** Briefing opens with who asked and why. Accepts with "5 minutes" | Fire: accepted, Niran, 5 min |
| 2:35–2:50 | 5 | Caller two, still on the line, hears it | Every transcript is visible on the card |

**Rehearse this:**
- **Police must not answer too early.** Somchai lets the phone ring until caller two has confirmed, so the briefing covers both reports. The ring times out after 90 s, so don't wait longer than that.
- **Caller two stays on the line** until fire accepts, otherwise stage 5 has nobody to tell.
- **Run the "not the same incident" case once** in rehearsal: caller two says "No, this is a different place", and a second incident is created and dispatched on its own.

---

## 1. Intake agent (both callers)

One short question at a time: what happened, the exact location, whether anyone is hurt or trapped, a callback number. The agent reads the location back and never promises that help will arrive. It only says which agency is being alerted.

| Step | Agent says |
|---|---|
| Greeting | "Bangkok emergency line, this is an AI assistant in a simulation. What's happening?" |
| Location | "Where exactly are you? A street, soi, BTS or MRT station, or a landmark." |
| People | "Is anyone hurt or trapped?" |
| Callback | "What number can we call you back on?" |
| Read-back | "So that's {location}. Is that right?" |
| Possible match (only when an open incident matches) | "Are you calling about the {type} at {location} that has already been reported?" |
| Close: new incident, responders on duty | "Thank you. I'm alerting the {agency} now. Please stay on the line." |
| Close: linked report | "Thank you. Help is already being arranged for that incident, and I've passed on what you told me. Please stay on the line." |
| Close: nobody on duty | "Thank you. I've logged this, and a dispatcher will follow up with you." |
| Update while on the line | "An update: {agency} has accepted and is about {minutes} minutes away." / "A dispatcher is arranging another unit." |

### Caller one

| Agent asks | Caller one says |
|---|---|
| What's happening | "The road at Asok junction is flooded. The water is knee-high and cars are stalling." |
| Where exactly | "Asok junction, where Sukhumvit Road crosses Asok Montri, by the BTS." |
| Hurt or trapped | "No, nobody's hurt." |
| Callback | "081 234 5678." |
| Read-back | "Yes, that's right." |

→ Incident created: flood, Asok junction, no injuries. A flood with nobody trapped goes to **police** first. The agent says police is being alerted.

### Caller two

| Agent asks | Caller two says |
|---|---|
| What's happening | "The water is rising really fast at Asok, and there's an elderly woman stuck in her car." |
| Where exactly | "Asok, near the BTS station." |
| "Are you calling about the flood at Asok junction that has already been reported?" | "Yes, that's the one." |
| Hurt or trapped | "The old lady can't get out of her car. I don't know if she's hurt." |
| Callback | "089 876 5432." |
| Read-back | "Yes." |

→ Linked as report 2. The summary now includes the trapped woman, the location stays "Asok junction", and nothing is dispatched again. The agent says help is already being arranged.

---

## 2. Briefing agent → police (Somchai)

| Step | Agent says (unprompted first) |
|---|---|
| Opening | "This is FloodLink, a simulation. Incident INC-1: Asok junction is flooded and the water is rising fast. An elderly woman is stuck in her car. Two callers reported it. Can you accept, and when can you be there?" |
| A question it can answer | Somchai: "How deep is the water?" Agent: "Caller one said knee-high, and caller two said it is rising fast." |
| A question it can't answer | Somchai: "Is the woman injured?" Agent: "I don't have that information. The caller didn't know." |
| Confirm the escalation | Somchai: "We need fire and rescue with a boat." Agent: "To confirm, you want me to call fire and rescue for a rescue boat?" Somchai: "Yes." Agent: "Fire and rescue is being rung now." |

What Somchai says, in order: "How deep is the water?" / "Is the woman injured?" / "We need fire and rescue with a rescue boat." / "Yes."

## 3. Briefing agent → fire and rescue (Niran)

| Step | Agent says |
|---|---|
| Opening | "This is FloodLink, a simulation. Somchai from police asked for fire and rescue: they need a rescue boat. Incident INC-1: Asok junction is flooded, the water is rising fast, and an elderly woman is stuck in her car. Can you accept, and how many minutes away are you?" |
| After the answer | "Thank you. Fire and rescue accepted, about 5 minutes. I'll let the callers know." |

What Niran says: "Accept. We'll be there in 5 minutes."

**Unscripted on purpose:** Niran may say 8 minutes or decline. The dashboard must show exactly what was said. A decline is never re-dispatched automatically, and nothing ever shows "rescued".

---

## Hardest Q&A questions

1. **"How does it know two calls are the same incident?"** The agent sees the open incidents when the call starts and asks the caller to confirm. It links only on a yes. On a no, it opens a separate incident. Each report keeps its own transcript and details, so nothing a caller said is overwritten.
2. **"Can the AI dispatch on its own?"** No. The first agency follows a fixed routing rule (police for a flood with nobody trapped, fire when someone is trapped). A second agency is rung only when a responder asks for it, and the server records who asked, why and when. The model can't invent a unit or an arrival time: accepting requires the number the responder said.
3. **"What if two responders answer?"** The first answer claims the assignment, and the other phone stops ringing and shows "taken".
4. **"Is this replacing 191 or 1669?"** No. It is a simulation of an overflow layer for a command centre. Thai-language intake is future work and has to be tested with native speakers first.
