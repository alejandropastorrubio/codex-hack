"""Drives the whole server in one event loop: HTTP through ASGI, calls through fake sidebands."""

import json

import httpx

from codex_hack.server import create_app
from tests.fakes import OFFER, FakeClient, FakeConnector, ev, settle

SDP = {"Content-Type": "application/sdp"}

FLOOD = {
    "incident_type": "flood", "agency": "police", "location": "Asok junction, Sukhumvit",
    "summary": "Road flooded knee-high, cars stalling.", "injuries": "none", "callback_number": "0812345678",
}
TRAPPED = {
    "incident_type": "flood", "agency": "rescue", "location": "Asok junction",
    "summary": "Water rising fast, an elderly woman is stuck in her car.",
    "injuries": "Elderly woman trapped in car", "same_incident_id": "INC-1",
}


class Flow:
    def __init__(self, ring_timeout_s: float = 60.0) -> None:
        self.fake = FakeClient()
        self.connector = FakeConnector()
        self.app = create_app(self.fake, connect=self.connector, ring_timeout_s=ring_timeout_s)
        self.store = self.app.state.store
        self.broadcaster = self.app.state.broadcaster
        self.http = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://test")
        self._fc = 0

    async def close(self) -> None:
        for conn in self.connector.conns.values():
            conn.close()
        await settle()
        await self.http.aclose()

    def on_duty(self, agency: str, name: str):
        return self.broadcaster.subscribe("officer", agency, name)

    async def caller(self) -> str:
        response = await self.http.post("/api/call", content=OFFER, headers=SDP)
        assert response.status_code == 200, response.text
        await settle()
        return f"rtc_{self.fake.realtime.calls.counter}"

    async def answer(self, incident: str, agency: str, name: str) -> httpx.Response:
        response = await self.http.post(
            f"/api/officer/call?incident={incident}&agency={agency}&name={name}", content=OFFER, headers=SDP
        )
        await settle()
        return response

    def last_call_id(self) -> str:
        return f"rtc_{self.fake.realtime.calls.counter}"

    async def tool(self, call_id: str, name: str, args: dict) -> dict:
        """The agent on `call_id` calls a tool; returns the output the server sent back."""
        self._fc += 1
        conn = self.connector.conns[call_id]
        conn.push(ev("response.created"))
        conn.push(ev("response.function_call_arguments.done", name=name, call_id=f"fc_{self._fc}", arguments=json.dumps(args)))
        await settle()
        conn.push(ev("response.done"))
        await settle()
        await self.reply(call_id)  # the agent speaks its answer to the tool output
        outputs = [e for e in conn.sent if e.get("item", {}).get("call_id") == f"fc_{self._fc}"]
        return json.loads(outputs[-1]["item"]["output"])

    async def reply(self, call_id: str) -> None:
        """The model finishes the response the server asked for, so the session is idle again."""
        conn = self.connector.conns[call_id]
        conn.push(ev("response.created"), ev("response.done"))
        await settle()

    def system_messages(self, call_id: str) -> list[str]:
        return [
            e["item"]["content"][0]["text"] for e in self.connector.conns[call_id].sent
            if e.get("item", {}).get("role") == "system"
        ]

    async def hang_up(self, call_id: str) -> None:
        self.connector.conns[call_id].close()
        await settle()
