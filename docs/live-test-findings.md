# Live test findings, 28 Nov 2026

> **Status: all six fixed on branch `bernardo`** (OpenSpec change `fix-live-test-findings`, tests in `tests/test_findings_fixes.py`). Not on `main` yet. A live rerun is still to do.

**What was tested:** the full Asok flow against the real OpenAI Realtime API: caller one → police rung → caller two linked → police briefed → rescue center requested → rescue center accepted with 5 minutes.
- **Code:** branch `bernardo` = `main` at `ad6b27c` plus the Thai option. The Thai option doesn't change English behaviour.
- **Settings:** `RING_TIMEOUT_S=180`.
- **How the "people" spoke:** callers and responders spoke through typed text on the same `oai-events` data channel the pages use, so the agents, tools, linking, dispatch and relays all ran for real. Speech-to-text was checked separately with one synthesized spoken clip.

**What worked:**
- the incident was created and routed to police (flood, nobody in danger);
- the match question was asked, and the confirmed report linked with no second dispatch;
- police was briefed unprompted;
- `request_agency` rang the rescue center with "requested by Somchai of Police" and the reason;
- the rescue center's briefing opened with who asked and why;
- "accept, 5" was recorded;
- the dashboard followed every step.

Issues, most important first:

## 1. A linked report overwrites earlier callers' details

- **Seen:** caller one said "knee-high". After caller two linked, the incident summary became caller two's text, and "knee-high" was gone. When police asked "How deep is the water?", the briefing agent said "I don't have that information". Caller two's later call to add a callback number also rewrote the summary to "Caller provided callback number; elderly woman trapped in car…".
- **Where:** `src/codex_hack/incidents.py`, `update_details` (around line 156): `incident.summary = summary` and `incident.injuries = injuries`. `link_report` and repeat reports both go through it.
- **Why it matters:**
  - The briefing only keeps earlier facts through the transcripts, so it depends on clean speech-to-text.
  - It contradicts `floodlink-context.md` §5: "If reports conflict, show both rather than overwriting silently."
- **Suggested fix:**
  - Keep each report's own `summary` and `injuries` on the `Report`, and list them per caller in the briefing FACTS. The incident-level summary can stay "newest wins" for the card.
  - In the intake instructions, say that a repeat `report_incident` that only adds a callback number must not change the summary.

## 2. Escalation without confirming the agency

> **Superseded (28 Nov 2026, review-fixes merge):** the team chose the "police first, hand over" flow. The briefing agent now acts on a responder's request straight away, without a confirmation question; the server still records who asked and why. The fix below was reverted.

- **Seen:** police said "We need fire and rescue with a rescue boat". The agent replied "Got it, let me pass that request to the right place" and called `request_agency` straight away, without asking which agency.
- **Where:** `src/codex_hack/briefing.py`, `RULES`, the "confirm which one" bullet (around line 26).
- **Why it matters:** the brief's hard rule says a second agency is rung only after the agent confirms it. That's the human-approval story in the pitch.
- **Suggested fix:** make it a two-step rule. First ask "To confirm: you want the rescue center, for a boat?" and wait for a yes; only then call `request_agency`. Add the same sentence to the tool's `description`.

## 3. The caller's name is never asked

- **Seen:** the intake asks what, where, hurt or in danger, and a callback number. It never asks who is calling, so a name is kept only if the caller volunteers it, and then only in the transcript.
- **Where:** `src/codex_hack/agent.py`, `INSTRUCTIONS` steps 1–4 (around line 20), and the `report_incident` schema.
- **Suggested fix:**
  - Change step 4 to "the caller's name and a callback number".
  - Add an optional `caller_name` to `report_incident`, stored on the report and kept private like callback numbers.
- **Interim:** the demo script has each caller say their name in their first line.

## 4. Speech-to-text added a word at the start

- **Seen:** one synthesized English clip, "Hi, my name is Somchai…", came back as "**Phaya** My name is Somchai."
- **Likely cause:** the transcription keyword list biasing it. "Phaya Thai" is in `KEYWORDS_EN`, in `src/codex_hack/language.py` (around line 91), which was moved from `agent.py` unchanged.
- **Caveat:** this is one sample, so not conclusive.
- **Suggested fix:**
  - Keep the keyword list to the demo's places (Asok, Sukhumvit, Asok Montri, BTS).
  - Rehearse with real voices and read the dashboard transcripts for stray words before the pitch.

## 5. Filler lines from the agent

- **Seen:** "Okay, thanks for telling me—let me think through what responders need to know next." "Okay, I'm going to handle this carefully—first I'll check if this matches an incident already reported." This happened on almost every turn, intake and briefing alike.
- **Why it matters:** it costs seconds in a 3-minute demo and sounds unsure.
- **Suggested fix:** add to both instruction sets: "Never describe what you are about to do. Go straight to the next question or the answer."

## 6. Low priority: a ring is re-sent on every transcript line

- **Seen:** during caller one's call, the police stream got 8 `ring` events for INC-1, and 21 by the end of caller two.
- **Where:** `src/codex_hack/events.py`, `publish_incident`. Every incident change while ringing re-sends `ring`, and transcript lines count as changes.
- **Impact:** `web/officer.html` treats a repeated ring as an update to the existing card, so the ringtone does not restart. It's only extra traffic to the phones.
- **Optional fix:** re-ring only when a field shown on the ringing card changes (type, location, summary, report count).

---

The demo script that matches the current behaviour is `docs/demo-script.md` (branches `bernardo` and `asok-demo-script`).
