"""Fake OpenAI realtime client and sideband connections for tests."""

import asyncio
from types import SimpleNamespace

import httpx
import openai

ANSWER = "v=0\r\no=- 3 4 IN IP4 127.0.0.1\r\ns=answer\r\n"
OFFER = "v=0\r\no=- 1 2 IN IP4 127.0.0.1\r\ns=-\r\n"


def ev(type: str, **fields) -> SimpleNamespace:
    return SimpleNamespace(type=type, **fields)


class FakeAnswer:
    def __init__(self, text: str, call_id: str) -> None:
        self.text = text
        self.response = SimpleNamespace(headers={"location": f"/v1/realtime/calls/{call_id}"})


class FakeCalls:
    def __init__(self) -> None:
        self.fail = False
        self.requests: list[dict] = []
        self.counter = 0

    async def hangup(self, call_id: str) -> None:
        self.hung_up = [*getattr(self, "hung_up", []), call_id]

    async def create(self, *, sdp: str, session: dict) -> FakeAnswer:
        self.requests.append({"sdp": sdp, "session": session})
        if self.fail:
            raise openai.APIConnectionError(request=httpx.Request("POST", "https://api.openai.com"))
        self.counter += 1
        return FakeAnswer(ANSWER, f"rtc_{self.counter}")


class FakeClient:
    def __init__(self) -> None:
        self.realtime = SimpleNamespace(calls=FakeCalls())


class FakeConn:
    """Stands in for `client.realtime.connect(call_id=...)`. Tests push server events into `events`."""

    def __init__(self) -> None:
        self.sent: list[dict] = []
        self.events: asyncio.Queue = asyncio.Queue()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def send(self, event: dict) -> None:
        self.sent.append(event)

    def __aiter__(self):
        return self

    async def __anext__(self):
        event = await self.events.get()
        if event is None:
            raise StopAsyncIteration
        return event

    def push(self, *events) -> None:
        for event in events:
            self.events.put_nowait(event)

    def close(self) -> None:
        self.events.put_nowait(None)

    def sent_types(self) -> list[str]:
        out = []
        for event in self.sent:
            item = event.get("item", {})
            out.append(f"{event['type']}:{item.get('type', '')}:{item.get('role', '')}".rstrip(":"))
        return out


class FakeConnector:
    def __init__(self) -> None:
        self.conns: dict[str, FakeConn] = {}

    def __call__(self, call_id: str) -> FakeConn:
        return self.conns.setdefault(call_id, FakeConn())


async def settle(rounds: int = 30) -> None:
    for _ in range(rounds):
        await asyncio.sleep(0)
