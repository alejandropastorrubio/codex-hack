# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Police command officer (primary for the command dashboard).** Sits in a Bangkok police command room during a flood, watching a large shared screen or projector read from 3–5 m away. Their job: see where calls are concentrating, hear and read what callers actually said, decide which incidents need a responder first, and confirm what each agency has done.
- **On-duty responders** (police 191, fire and rescue 199, ambulance 1669) on the officer page on their own phones.
- **Citizens** who report a flood by voice from the caller web page.

## Product Purpose

naga turns citizens' voice calls during a flood into linked incidents, rings the on-duty responder with a voice briefing, and records human-requested escalation to a second agency. The command dashboard shows every call, where calls concentrate, and every step agencies take. Success in the demo: two live calls, one linked incident, one police briefing, one human-requested escalation to fire and rescue, one acceptance with an arrival time, all visible live.

## Positioning

Satellite maps show where water is; naga shows where people are and what they said, then connects them with the people who can act. The differentiator is the closed loop across humans, not a phone bot or a transcript on its own.

## Operating Context

- Controlled hackathon simulation (TSIN x OpenAI Codex Hackathon, 28 Nov 2026). Consenting teammates and fictional victims only. Never call emergency numbers or real responders.
- Scenario: monsoon flooding in Bangkok; the live incident is at Asok junction (Sukhumvit Road x Asok Montri Road). Background calls in other Bangkok districts are simulated.
- One FastAPI process on the presenter's laptop, state in memory, Server-Sent Events to pages; phones reach it through a cloudflared tunnel.
- The command dashboard is shown on a projector and watched by many people at once: light theme by default (GISTDA Disaster Platform palette), night theme available. Simplicity of the message comes first.

## Capabilities and Constraints

- Police see caller names, a short clip of the call, the AI summary and the transcript (decision 28 Nov 2026, replacing "names hidden by default" and "no recordings"). Phone numbers stay partly masked.
- Clips in the demo are synthetic voices, labelled simulated.
- English UI and transcripts; Thai place and person names may appear in Thai script as secondary labels.
- Alerted is not accepted, accepted is not arrived, arrived is not rescued. Never show "rescued". Never invent a unit or an arrival time. Unknown is not zero or safe. A landmark is not an exact address.
- A second agency is rung only when a responder asks for it; the server records who asked, why and when.
- AI-generated summaries are labelled as AI output that needs checking.

## Brand Commitments

- Name: naga (นาค), renamed from FloodLink on 28 Nov 2026. Logo and icons in `web/img/brand/`. The team removed the "Simulation" label from the pages (28 Nov 2026); the command page shows it only while replaying simulated data, and the pitch says the whole demo is a simulation.
- References the user likes: GISTDA Disaster Platform flood map (full-bleed map, floating panels, ranked bar charts) and FireScope 3D (map plus timeline plus key events plus evidence panel, provenance chips on every metric).

## Evidence on Hand

- No real call data, recordings or caller identities. All callers, names, clips and locations in the dashboard are synthetic and must be labelled as such.
- Real satellite flood extents exist for Hat Yai (EOS-RS, 23 Nov 2025 and 4 Dec 2024) in another worktree; none for Bangkok.
- No measured response-time metrics; do not invent any.

## Product Principles

1. Show what was said, not what we wish happened: every status traces to a recorded event or a human decision.
2. Location first: an officer should see where calls cluster before reading any single call.
3. Evidence on demand: a summary is one click away from the caller's own words and voice.
4. Humans decide every dispatch; the interface never implies automation it does not have.
5. Honest labels: simulated, AI-generated, approximate and unknown are always visible.

## Accessibility & Inclusion

Readable from 3–5 m on a projector: large type, high contrast, status never carried by colour alone. Keyboard navigable.
