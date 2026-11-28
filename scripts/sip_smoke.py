# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "fastapi>=0.115",
#   "uvicorn>=0.32",
#   "openai[realtime]>=2.30",
#   "python-dotenv>=1.0",
# ]
# ///
"""SIP smoke test: Twilio number -> OpenAI Realtime -> our webhook -> transcripts.

Setup check only, not product code. See docs/twilio-setup.md.

    uv run scripts/sip_smoke.py

Needs OPENAI_API_KEY and OPENAI_WEBHOOK_SECRET in .env, a tunnel to PORT and the
OpenAI project webhook pointing at https://<tunnel>/webhook.
"""

import asyncio
import os
import time

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Request, Response
from openai import APIError, AsyncOpenAI, InvalidWebhookSignatureError

load_dotenv()

API_KEY = os.environ["OPENAI_API_KEY"]
WEBHOOK_SECRET = os.environ["OPENAI_WEBHOOK_SECRET"]
MODEL = os.getenv("REALTIME_MODEL") or "gpt-realtime-2.1"
TRANSCRIBE_MODEL = os.getenv("TRANSCRIBE_MODEL") or "gpt-live-transcribe"
PORT = int(os.getenv("PORT") or "8000")

INSTRUCTIONS = """\
You are the voice agent answering a Bangkok city emergency line. This is a demo.
Speak English. Stay calm and keep every reply to one or two short sentences.
Find out, in this order: what happened, the exact location (street, soi number,
nearest BTS or MRT station or landmark), whether anyone is hurt, and a callback number.
Confirm the location back to the caller before ending."""

GREETING = "Say exactly: 'Bangkok emergency line, what is your emergency?'"

# Place names help the transcription model spell Bangkok locations.
KEYWORDS = ["Bangkok", "Sukhumvit", "Asok", "Silom", "Siam", "Ratchada", "soi", "BTS", "MRT"]

client = AsyncOpenAI(api_key=API_KEY, webhook_secret=WEBHOOK_SECRET)
app = FastAPI()
seen_event_types: set[str] = set()
running: set[asyncio.Task] = set()


def log(msg: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {msg}", flush=True)


def transcription_config() -> dict:
    if TRANSCRIBE_MODEL in ("gpt-live-transcribe", "gpt-transcribe"):
        return {"model": TRANSCRIBE_MODEL, "languages": ["en"], "keywords": KEYWORDS}
    return {"model": TRANSCRIBE_MODEL, "language": "en"}


@app.get("/health")
async def health() -> dict:
    return {"ok": True, "model": MODEL, "transcription": TRANSCRIBE_MODEL}


@app.post("/webhook")
async def webhook(request: Request) -> Response:
    body = await request.body()
    try:
        event = client.webhooks.unwrap(body, request.headers, secret=WEBHOOK_SECRET)
    except InvalidWebhookSignatureError:
        log("rejected webhook: bad signature (check OPENAI_WEBHOOK_SECRET)")
        return Response(status_code=400)

    if event.type != "realtime.call.incoming":
        log(f"ignored webhook {event.type}")
        return Response(status_code=200)

    call_id = event.data.call_id
    caller = next(
        (h.value for h in event.data.sip_headers or [] if h.name.lower() == "from"), "unknown"
    )
    log(f"incoming call …{call_id[-6:]} from {caller}")

    try:
        await client.realtime.calls.accept(
            call_id,
            type="realtime",
            model=MODEL,
            instructions=INSTRUCTIONS,
            audio={
                "input": {
                    "transcription": transcription_config(),
                    "turn_detection": {"type": "semantic_vad"},
                },
                "output": {"voice": "marin"},
            },
        )
    except APIError as exc:
        log(f"accept failed …{call_id[-6:]}: {exc}")
        return Response(status_code=500)

    log(f"accepted …{call_id[-6:]} (model {MODEL}, transcription {TRANSCRIBE_MODEL})")
    task = asyncio.create_task(sideband(call_id))
    running.add(task)
    task.add_done_callback(running.discard)
    return Response(status_code=200)


async def sideband(call_id: str) -> None:
    tag = call_id[-6:]
    try:
        async with client.realtime.connect(call_id=call_id, max_retries=0) as conn:
            await conn.response.create(response={"instructions": GREETING})
            async for event in conn:
                kind = event.type
                if kind not in seen_event_types:
                    seen_event_types.add(kind)
                    log(f"[{tag}] first event of type {kind}")
                if kind == "conversation.item.input_audio_transcription.completed":
                    log(f"[{tag}] CALLER: {event.transcript.strip()}")
                elif kind == "response.output_audio_transcript.done":
                    log(f"[{tag}] AGENT : {event.transcript.strip()}")
                elif kind == "conversation.item.input_audio_transcription.failed":
                    log(f"[{tag}] transcription failed: {event.error}")
                elif kind == "error":
                    log(f"[{tag}] ERROR: {event.error}")
    except Exception as exc:  # noqa: BLE001  smoke test: report whatever closed the socket
        log(f"[{tag}] sideband closed: {exc!r}")
    log(f"[{tag}] call ended")


if __name__ == "__main__":
    log(f"listening on http://127.0.0.1:{PORT}/webhook")
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
