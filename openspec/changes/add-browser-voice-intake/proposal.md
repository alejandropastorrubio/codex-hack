# Proposal

## Why

The demo starts with someone reporting an emergency to an AI agent, and nothing answers a call yet. A browser call shows a live voice conversation without depending on phone-line setup, the riskiest part of the stack.

## What Changes

- A web page with Call and Hang up buttons: the caller talks through the microphone and hears the agent.
- A live transcript on the page: caller and agent lines in conversation order.
- A local server that holds the OpenAI key and sets up the WebRTC call, so the browser never sees the key.
- An English-speaking Bangkok emergency line agent that greets the caller, then asks what happened, the exact location (street, soi, BTS or MRT station, landmark), and whether anyone is hurt, without repeating each answer, and reads what happened and the location back once.
- Agent settings (instructions, voice, transcription) in one module that the later phone-number path can reuse.

## Users and demo

Callers are Bangkok residents and foreign visitors who would ring 191 (police) or 1155 (Tourist Police, in English). In the demo a teammate presses Call on the laptop and reports a fire on Sukhumvit Soi 11. The audience hears the agent's questions and reads the transcript.

## Capabilities

### New Capabilities

- `voice-intake`: how a caller reaches the emergency agent and what the agent collects during the conversation.

### Modified Capabilities

None.

## Out of scope

- Phone-number intake over SIP (`scripts/sip_smoke.py` stays a setup check).
- The agent calling teammates or responders.
- Dashboard, alerts and structured incident extraction.
- Conversations in Thai, call recording and storing transcripts.

## Impact

- New code in `src/codex_hack/` (server, agent settings) and `web/` (call page).
- New dependencies: `fastapi`, `uvicorn`, `openai[realtime]`.
- Runs on localhost, where browsers allow microphone access.
