# Tasks

## 1. Language modes

- [x] 1.1 Create `src/codex_hack/language.py` with the `en`, `th` and `both` modes, the greetings, the intake and briefing rules, the "no information" phrases, the transcription languages and the Thai-script place names. `mode()` reads `?lang`, then `FLOODLINK_LANGUAGE`, then defaults to `en`. Verify with `tests/test_language.py` (default, env, override, invalid value).

## 2. Agents and server

- [x] 2.1 Use the mode in `agent.py` (instructions, greeting, transcription), in `briefing.py` (rules, the "no information" phrase) and in `server.py` (`?lang` on `POST /api/call` and `POST /api/officer/call`). English output is unchanged when no mode is set. Verify that the existing tests pass unchanged and that the language tests cover `th` and `both`.
- [x] 2.2 Percent-encode non-ASCII opening instructions on the server and decode them in `web/voice.js`. Verify with the server test: the header is ASCII and decodes to the Thai greeting.
- [x] 2.3 Pass `?lang` through from `web/call.html` and `web/officer.html`. Verify by reading the endpoint built in each page.

## 3. Docs

- [x] 3.1 Record the decision in `docs/floodlink-context.md` (§0, intake agent, §9, §11) and add `FLOODLINK_LANGUAGE` to `.env.example`. Verify by reading.
- [x] 3.2 Make `docs/demo-script.md` bilingual: the English lines used on stage, with Thai for every agent and caller line. Verify by reading.

## 4. Checks

- [x] 4.1 Run `uv run pytest` and `openspec validate --all`, and verify both pass.
- [ ] 4.2 Make one real Thai call at `/?lang=th` and one at `/?lang=both` that switches language halfway. Check the greeting, the Thai transcript, the read-back, and that the incident's summary is in English. Ask a native speaker to rate how natural it sounds. Note the result in `docs/codex-usage.md` if Codex helped.

## Workflow follow-up

- Agree with the owner of `add-browser-voice-intake` and `add-officer-dispatch` before merging to `main`, since this touches their files.
