# Design

## Context

The repo has an empty package (`src/codex_hack/__init__.py`), an empty `web/` and a standalone setup check for the phone path (`scripts/sip_smoke.py`). `OPENAI_API_KEY` is in `.env`. On 28 Nov 2026 we confirmed the key can reach `gpt-realtime-2.1`, `gpt-realtime`, `gpt-live-transcribe` and `gpt-4o-transcribe`. The installed `openai` SDK (3.60) exposes `client.realtime.calls.create(sdp=..., session=...)`, which returns the SDP answer for a WebRTC call. Requirements are in `specs/voice-intake/spec.md`.

## Goals / Non-Goals

**Goals:**
- One command starts everything: `uv run python -m codex_hack`, then open `http://localhost:8000`.
- Agent settings live in one place so the later phone path reuses them unchanged.

**Non-Goals:**
- Server-side access to transcripts (sideband WebSocket). That arrives with the dashboard change.
- Refactoring `scripts/sip_smoke.py` onto the shared settings.
- Any front-end build tooling.

## Decisions

**1. The server creates the WebRTC call; the browser never holds a key.**
The page creates an SDP offer and posts it to our `POST /api/call` (`Content-Type: application/sdp`). The server calls `client.realtime.calls.create(sdp=offer, session=session_config())` and returns the answer SDP. Media then flows browser ↔ OpenAI directly.
Alternatives: a short-lived client secret the browser uses to call OpenAI itself. That adds a token step and keeps the call ID out of the server's hands. A browser WebSocket would need manual audio encoding and adds latency. Both rejected.

**2. Transcript events come over the WebRTC data channel.**
The page opens the `oai-events` data channel and renders events itself. No extra server channel is needed. The dashboard change can later add a server-side sideband using the call ID from the `Location` header of the create response.

**3. Transcript rows are keyed by conversation item ID.**
Caller transcription completes asynchronously and can land after the agent starts replying. So the page:
- creates a caller row with a placeholder on `input_audio_buffer.committed` and fills it on `conversation.item.input_audio_transcription.completed` (or marks it inaudible on `.failed`);
- creates an agent row on the first `response.output_audio_transcript.delta` for an item, appends deltas, and finalises on `response.output_audio_transcript.done`.
Rows keep the order in which turns started, which is the conversation order.

**4. The page triggers the greeting.**
When the data channel opens, the page sends `response.create` telling the agent to say the exact greeting. This keeps greeting timing tied to the moment audio is ready.

**5. Agent settings module: `src/codex_hack/agent.py`.**
Holds the instructions, greeting, voice and transcription settings, and `session_config()`, which returns the Realtime session object: model, instructions, `audio.input.transcription` (`gpt-live-transcribe`, `languages: ["en"]`, Bangkok place-name `keywords`), `audio.input.turn_detection: semantic_vad` (interrupt on by default, which covers the interruption requirement), `audio.input.noise_reduction: near_field`, and `audio.output.voice: marin`. `REALTIME_MODEL` and `TRANSCRIBE_MODEL` env vars override the defaults. They are not secrets, so they do not go in `.env.example`.

**6. Server: `src/codex_hack/server.py` (FastAPI), entry point `src/codex_hack/__main__.py`.**
Routes: `GET /` serves `web/call.html`, `POST /api/call` handles the SDP exchange, `GET /health` reports the model. OpenAI errors map to HTTP 502 with a short JSON message, which the page shows. The server binds to `127.0.0.1:8000`.

**7. Front end: one static file, `web/call.html`, with inline CSS and JS.**
`getUserMedia` uses echo cancellation, noise suppression and auto gain. The page states: idle, connecting, in call, ended, error. The transcript is large enough to read from the back of a room.

**8. Tests.**
pytest with FastAPI's `TestClient`, and the OpenAI client replaced by a fake: SDP round trip, 502 on upstream error, `session_config()` shape, and the served page not containing the API key. A real call is checked by hand (see tasks).

## Risks / Trade-offs

- [Speaker audio or room noise interrupts the agent on stage] → Use a headset for the demo. Browser echo cancellation and `near_field` noise reduction are on. If it is still jumpy, lower `semantic_vad` eagerness to `low`.
- [Venue Wi-Fi blocks WebRTC traffic] → Test on the venue network before 16:00. Keep a phone hotspot as backup.
- [`gpt-live-transcribe` rejects the language or keywords, or lags] → Set `TRANSCRIBE_MODEL=gpt-4o-transcribe`. The module then sends `language: "en"` instead.
- [Model renamed or unavailable] → Set `REALTIME_MODEL=gpt-realtime`.
- [Each test call bills realtime audio] → Keep test calls short. Use the fake client in unit tests.
- [Microphone access works only on localhost or HTTPS] → Demo from the laptop. Presenting from a phone would need a tunnel, which is out of scope.

## Open Questions

- Final voice (`marin` or `cedar`). Pick after hearing both on the venue speakers.
