# Tasks

## 1. Setup

- [ ] 1.1 Add `fastapi`, `uvicorn` and `openai[realtime]` as dependencies and `pytest` and `httpx` as dev dependencies with `uv add`. Verify that `uv sync` succeeds and `uv run python -c "import fastapi, openai"` exits 0.

## 2. Agent settings

- [ ] 2.1 Create `src/codex_hack/agent.py` with the instructions, greeting, voice, Bangkok place-name keywords and `session_config()` as in design decision 5. It reads the `REALTIME_MODEL` and `TRANSCRIBE_MODEL` overrides and sends `languages` plus `keywords` for `gpt-live-transcribe` and `gpt-transcribe`, or `language` for other models. Verify with `tests/test_agent.py`: default model, both transcription shapes, voice and `semantic_vad`.

## 3. Server

- [ ] 3.1 Create `src/codex_hack/server.py` with `GET /` (serves `web/call.html`), `POST /api/call` (SDP offer in, SDP answer out as `application/sdp`, 400 on empty body, 502 with a JSON message on OpenAI errors) and `GET /health`. Create `src/codex_hack/__main__.py` to run uvicorn on `127.0.0.1:8000`. Verify with `tests/test_server.py` using a fake OpenAI client: SDP round trip and content type, 400 on empty body, 502 on upstream error, and the served page not containing the value of `OPENAI_API_KEY`.
- [ ] 3.2 Update README "Quick start" to say: run `uv run python -m codex_hack`, then open `http://localhost:8000`. Verify that the command runs as written and `GET /health` returns the model name.

## 4. Call page

- [ ] 4.1 Create `web/call.html` (inline CSS and JS) with Call and Hang up buttons and the states idle, connecting, in call, ended and error. Call asks for the microphone with echo cancellation, noise suppression and auto gain, creates the peer connection and the `oai-events` data channel, posts the offer to `/api/call`, plays the remote audio, and sends the greeting `response.create` when the channel opens. Verify in the browser: Call connects and the greeting is heard; denying the microphone shows the "microphone needed" message; with an invalid key the page shows "could not connect" and returns to idle.
- [ ] 4.2 Add the live transcript as in design decision 3. Rows are keyed by item ID. Agent rows stream from the transcript deltas. Caller rows show a placeholder until their transcription completes and are marked inaudible if it fails. Text is large enough to read on a projector. Verify in a real call: turns appear as agent, caller, agent in order, and the agent line fills in while it speaks.
- [ ] 4.3 Make Hang up close the peer connection, stop the microphone tracks and keep the transcript. Verify that the browser's microphone indicator turns off and the transcript stays on screen.

## 5. End-to-end check

- [ ] 5.1 Run `uv run pytest` and verify that all tests pass.
- [ ] 5.2 Smoke-test the demo script: start the server, press Call and report "There's a fire in a building on Sukhumvit, someone is hurt". Verify the agent:
  - asks for the missing details one at a time;
  - asks for a soi, station or landmark when the location is vague;
  - reads the location back;
  - stops talking when interrupted.

  Note the result and any Codex involvement in `docs/codex-usage.md`.

## Workflow follow-up

- Archive the change with `openspec-archive-change` once the demo flow is verified.
