<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="web/img/brand/logo-naga-white.png">
    <img src="web/img/brand/logo-naga.png" alt="naga" width="260">
  </picture>
</p>

<p align="center"><b>Twenty people call about the same flooded street. Each one knows half the story.</b><br>
naga answers every call, joins them into one incident, and briefs police and rescue by voice.</p>

<p align="center">
  <a href="https://alejandropastorrubio.github.io/codex-hack/"><b>Try it online</b></a> ·
  <a href="demo/video/naga-demo.mp4">Watch the 90-second film</a> ·
  <a href="#run-it">Run it</a> ·
  <a href="docs/architecture.md">Architecture</a>
</p>

<a href="https://alejandropastorrubio.github.io/codex-hack/"><img src="docs/images/two-calls-one-incident.png" alt="The police command page on a map of Bangkok. Two calls from Asok junction are joined into one incident, an elderly woman trapped in a car, and a rescue team is on its way with 4 minutes 47 seconds left on its own estimate."></a>

*Somsri called first, about cars stalling in knee-high water. Then Malee called: a woman is trapped in her car. naga asked if it was the same flood, joined the two calls, and told Malee that a rescue team was already on its way.*

> **This is a simulation built for a hackathon.** It is not an emergency service and it is not affiliated with the Royal Thai Police, any rescue service or any government agency. The emblems on the demo pages are illustrative. No real phone number or emergency service is ever called.

Built in one day by a team of four at the TSIN × OpenAI Codex Hackathon in London, on 28 November 2026. In Thai legend the naga (นาค) is the serpent that guards the rivers.

## One flood, two calls

1. **Somsri calls from a web page.** An AI call-taker asks what happened, where, and whether anyone is hurt. It works in English and Thai.
2. **The officer's phone rings.** A second agent tells them out loud what was reported, and answers questions only from what callers said.
3. **The officer decides.** "Pass it to the rescue center, they need a boat." The server records who asked and why.
4. **Rescue accepts: five minutes.** Somsri, still on the line, hears it straight away.
5. **Malee calls about the same street.** naga links her call to the same incident. Nobody is sent twice, and she hears that help is on the way.

## The AI talks. People and plain code decide.

A voice agent that sounds sure of itself is dangerous in an emergency. So the model can only *propose* an action, through a tool, and the server applies the rules:

- It never invents a unit, an arrival time or an outcome. Those come only from a responder's spoken answer.
- A second agency is called only when a responder asks for it.
- The screen never says "rescued". **Accepted is not arrived, and arrived is not rescued.**

The rules are in [`dispatch.py`](src/codex_hack/dispatch.py) and [`incidents.py`](src/codex_hack/incidents.py), and 106 tests check the server without touching the network.

## How it fits together

```mermaid
flowchart LR
    C["Caller's browser"] <-->|"voice"| O["OpenAI Realtime<br/>call-taker and briefing agents"]
    P["Police phone"] <-->|"voice"| O
    R["Rescue phone"] <-->|"voice"| O
    O <-->|"transcripts and proposed actions"| S["Server<br/>incidents, rules, dispatch"]
    S -->|"rings"| P
    S -->|"rings"| R
    S -->|"live updates"| D["Dashboard"]
```

Voice goes straight from each browser to OpenAI over WebRTC. The server keeps a side connection to every call, where it receives the transcript and the actions the agent proposes. The API key never reaches a browser. [The full architecture](docs/architecture.md) has the sequence of a whole incident and every status it can have.

## Run it

The [online demo](https://alejandropastorrubio.github.io/codex-hack/) plays fictional calls with synthetic voices and needs nothing. To talk to the agents yourself you need Python 3.12, [uv](https://docs.astral.sh/uv/getting-started/installation/) and an OpenAI API key with Realtime access:

```bash
git clone https://github.com/alejandropastorrubio/codex-hack.git && cd codex-hack
uv sync
cp .env.example .env   # add your OpenAI key
uv run python -m codex_hack
```

Open http://localhost:8000 and press **Call**. The dashboard is at http://localhost:8000/dashboard. To answer as police or rescue from a real phone, follow [running the full demo](docs/running-the-demo.md).

```bash
uv run pytest   # the tests, no key needed
```

## What is missing

State lives in memory on one laptop, callers use a web page instead of a phone number, and Thai has not been evaluated with native speakers. We did not measure response times, so we claim none. [What we submitted](docs/submission.md) says what would come next and what to measure in a pilot.

## Keep reading

- [Product decisions and safety rules](docs/floodlink-context.md), from when it was called FloodLink
- [What went wrong in the live tests](docs/live-test-findings.md), and how it was fixed
- [How it was built with Codex](docs/codex-usage.md), task by task, with specs in [`openspec/`](openspec)
