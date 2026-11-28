# Use of Codex

"Use of Codex" is 20% of the score. Log notable uses here as they happen: one line each, newest last. This feeds the README and the deck.

| Time | Who | Task | What Codex did | Outcome |
|---|---|---|---|---|
| 12:36 | Claude Code | add-browser-voice-intake, task 5.2 | None (built and smoke-tested with Claude Code) | Real browser call with generated speech: greeting, one question at a time, vague location prompts for a station or landmark, read-back with confirmation, caller interruption stops the agent. Semantic VAD takes ~5 s to close a turn after an interruption. |
| 12:57 | Claude Code | add-officer-dispatch, tasks 2.2 to 5.3 and 6.1 | None (built and tested with Claude Code; pages by a Claude Code subagent) | 51 tests pass. Full flood script run in one browser with generated voices: caller one reports and police rings, caller two is asked "Are you calling about…?" and linked, police briefed on both reports answers depth from the transcript, asks for fire, fire rung with "requested by", both accept, caller two hears both ETAs, dashboard correct after reload. Fixed during the run: agent said "on the way" before anyone accepted; a briefing hung up without a decision stayed stuck. Not yet done: real phones through the tunnel (5.2, 6.2). |
| 13:13 | Claude Code | add-officer-dispatch, task 5.2 (page design) | None (built with Claude Code) | Caller and responder pages redesigned as phone calls; `/police`, `/fire`, `/ambulance` with their own theme and ringtone; Mute added to `voice.js`. Checked in the browser with a stubbed event stream; not yet on real phones. |
