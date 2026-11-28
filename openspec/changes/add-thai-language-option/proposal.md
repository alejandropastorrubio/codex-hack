# Proposal

## Why

FloodLink is for Thailand. An emergency line that only speaks English fails most Bangkok residents, and many responders brief best in Thai. The live demo stays in English for reliability on stage, but the code must work in both languages, or the product does not work where it is meant to.

## What Changes

- **Three language modes for every agent:** `en`, `th` and `both`. In `both` mode the agent answers in the language the caller or responder speaks, and switches when they do.
- **Choosing the mode:** `FLOODLINK_LANGUAGE` sets it (default `en`, which the live demo uses), and a page can override it for one call with `?lang=th`.
- **Thai intake:**
  - a Thai greeting and polite call-taker register (ค่ะ/คะ);
  - Thai transcription with Thai-script Bangkok place names;
  - the location read back in the caller's language.
- **Thai briefing:** Thai instructions, and a Thai "I don't have that information".
- **Data language:** incident fields stay in English in every mode, so any responder and the dashboard can read every incident. A Thai location keeps the caller's words plus the English name.
- **Headers:** Thai text is sent safely in the opening-instructions header.

Demo: unchanged, in English. In the pitch and Q&A, opening `/?lang=th` shows the same call in Thai.

**Out of scope:**
- other languages;
- translating the dashboard interface;
- claiming validated Thai accuracy before testing with native speakers.

## Capabilities

### New Capabilities
- `language-support`: which language each agent speaks, how it is chosen, and what language incident data is kept in.

### Modified Capabilities
None. With the default `en` mode, the English-speaking behaviour in `add-browser-voice-intake` and `add-officer-dispatch` is unchanged.

## Impact

- New `src/codex_hack/language.py`.
- Small edits to `agent.py`, `briefing.py` and `server.py`, and to `web/call.html`, `web/officer.html` and `web/voice.js`, all owned by `add-browser-voice-intake` and `add-officer-dispatch`, so coordinate with their owner.
- `FLOODLINK_LANGUAGE` in `.env.example`.
- `tests/test_language.py`.
