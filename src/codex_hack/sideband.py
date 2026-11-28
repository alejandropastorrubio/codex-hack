"""Server-side connection to a live call ("sideband").

Receives the call's transcripts and tool calls, and sends tool outputs and system messages.
A `response.create` is never sent while a response is in progress: tool outputs and
system messages queue until the next `response.done`.
"""

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from typing import Any

log = logging.getLogger("codex_hack.sideband")

ATTACH_RETRY_S = 0.4  # pause before trying again when the sideband could not attach to the call

ToolHandler = Callable[[str, dict], Awaitable[dict]]
LineHandler = Callable[[str, str, str, str], None]  # (call_id, role, text, item_id)
Connect = Callable[[str], AbstractAsyncContextManager[Any]]


class CallSession:
    def __init__(
        self,
        call_id: str,
        *,
        connect: Connect,
        input_role: str,
        on_line: LineHandler,
        tools: dict[str, ToolHandler],
        on_close: Callable[[str], None] | None = None,
    ) -> None:
        self.call_id = call_id
        self.input_role = input_role  # who speaks into the microphone: caller or responder
        self._connect = connect
        self._on_line = on_line
        self._tools = tools
        self._on_close = on_close
        self._conn = None
        self._agent_items: set[str] = set()
        self.active = False
        self.closed = False
        self.pending: list[str] = []
        self.need_response = False

    async def run(self) -> None:
        try:
            for attempt in (1, 2, 3):
                attached = False
                try:
                    async with self._connect(self.call_id) as conn:
                        attached = True
                        self._conn = conn
                        log.info("sideband attached %s", self.call_id)
                        async for event in conn:
                            await self._handle(event)
                    return
                except Exception as exc:  # noqa: BLE001  the socket closing is the normal end of a call
                    if attached:
                        log.info("sideband %s closed: %r", self.call_id[-6:], exc)
                        return
                    # Never attached: without the sideband the call records nothing, so say it loudly and retry.
                    log.warning("sideband %s could not attach (attempt %d of 3): %r", self.call_id[-6:], attempt, exc)
                    self._conn = None
                    await asyncio.sleep(ATTACH_RETRY_S)
        finally:
            self.closed = True
            self._conn = None
            if self._on_close:
                self._on_close(self.call_id)

    async def send_system(self, text: str) -> bool:
        """Queue a system message and have the agent respond to it. False if the call has ended."""
        if self.closed:
            return False
        self.pending.append(text)
        if not self.active:
            await self._flush()
        return True

    async def _handle(self, event: Any) -> None:
        kind = event.type
        if kind == "input_audio_buffer.committed":
            self._on_line(self.call_id, self.input_role, "", event.item_id)
        elif kind == "conversation.item.input_audio_transcription.completed":
            self._on_line(self.call_id, self.input_role, (event.transcript or "").strip(), event.item_id)
        elif kind == "conversation.item.input_audio_transcription.failed":
            self._on_line(self.call_id, self.input_role, "(inaudible)", event.item_id)
        elif kind == "response.output_audio_transcript.delta":
            if event.item_id not in self._agent_items:  # reserve the agent line's position
                self._agent_items.add(event.item_id)
                self._on_line(self.call_id, "agent", "", event.item_id)
        elif kind == "response.output_audio_transcript.done":
            self._agent_items.add(event.item_id)
            self._on_line(self.call_id, "agent", (event.transcript or "").strip(), event.item_id)
        elif kind == "response.created":
            self.active = True
        elif kind == "response.done":
            self.active = False
            await self._flush()
        elif kind == "response.function_call_arguments.done":
            await self._run_tool(event)
        elif kind == "error":
            error = getattr(event, "error", None)
            log.warning("realtime error on %s: %s", self.call_id[-6:], error or event)
            if getattr(error, "code", None) == "conversation_already_has_active_response":
                # Our response.create lost a race with one the caller's speech started.
                # Ask again when that one finishes, so the update is spoken.
                self.need_response = True

    async def _run_tool(self, event: Any) -> None:
        handler = self._tools.get(event.name)
        try:
            args = json.loads(event.arguments or "{}")
        except json.JSONDecodeError:
            args = {}
        if handler is None:
            output = {"error": f"Unknown tool {event.name}."}
        else:
            try:
                output = await handler(self.call_id, args)
            except Exception:  # noqa: BLE001  the agent must always get an output back
                log.exception("tool %s failed", event.name)
                output = {"error": "The system could not record that. Apologise briefly and carry on."}
        log.info("tool %s on %s -> %s", event.name, self.call_id[-6:], output)
        await self._send({
            "type": "conversation.item.create",
            "item": {"type": "function_call_output", "call_id": event.call_id, "output": json.dumps(output)},
        })
        self.need_response = True
        if not self.active:
            await self._flush()

    async def _flush(self) -> None:
        if self._conn is None or self.closed or not (self.pending or self.need_response):
            return
        # Take the queue and mark the session busy before the first await, so two relays
        # arriving together cannot send the same messages twice.
        texts, self.pending = self.pending, []
        self.need_response = False
        self.active = True
        for text in texts:
            await self._send({
                "type": "conversation.item.create",
                "item": {"type": "message", "role": "system", "content": [{"type": "input_text", "text": text}]},
            })
        await self._send({"type": "response.create"})

    async def _send(self, event: dict) -> None:
        if self._conn is not None:
            await self._conn.send(event)
