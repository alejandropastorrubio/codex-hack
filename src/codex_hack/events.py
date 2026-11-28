"""Server-Sent Events: full-state pushes to the dashboard and ring events to on-duty responders."""

import asyncio
import json
from collections.abc import AsyncIterator
from dataclasses import dataclass, field

from codex_hack.incidents import Incident, IncidentStore, to_json


@dataclass(eq=False)
class Subscriber:
    role: str  # dashboard | officer
    agency: str | None = None
    name: str | None = None
    queue: asyncio.Queue = field(default_factory=asyncio.Queue)
    # Incident id -> what its ringing card showed last time, so a ring is re-sent only when that changes.
    ringing: dict[str, tuple] = field(default_factory=dict)


def ring_card(incident: Incident, agency: str | None) -> tuple:
    """What a ringing officer page shows. Transcript lines are not on the card, so they do not re-ring."""
    assignment = incident.assignment(agency) if agency else None
    requested_by = tuple(sorted(assignment.requested_by.items())) if assignment and assignment.requested_by else None
    return (incident.type, incident.location, incident.summary, incident.injuries, len(incident.reports), requested_by)


class Broadcaster:
    def __init__(self, keepalive_s: float = 15.0) -> None:
        self.store: IncidentStore | None = None
        self.subscribers: list[Subscriber] = []
        self.keepalive_s = keepalive_s

    # Presence

    def responders(self) -> list[dict]:
        seen, roster = set(), []
        for sub in self.subscribers:
            if sub.role == "officer" and (sub.name, sub.agency) not in seen:
                seen.add((sub.name, sub.agency))
                roster.append({"name": sub.name, "agency": sub.agency})
        return roster

    def on_duty(self, agency: str) -> int:
        return sum(1 for r in self.responders() if r["agency"] == agency)

    # Subscriptions

    def subscribe(self, role: str, agency: str | None = None, name: str | None = None) -> Subscriber:
        sub = Subscriber(role=role, agency=agency, name=name)
        incidents = list(self.store.incidents.values()) if self.store else []
        if role == "officer":
            sub.queue.put_nowait({"type": "hello", "name": name, "agency": agency})
            for incident in incidents:
                assignment = incident.assignment(agency)
                if assignment and assignment.status == "ringing":
                    sub.ringing[incident.id] = ring_card(incident, agency)
                    sub.queue.put_nowait({"type": "ring", "incident": to_json(incident)})
        else:
            sub.queue.put_nowait({
                "type": "snapshot",
                "incidents": self.store.snapshot() if self.store else [],
                "responders": self.responders(),
            })
        self.subscribers.append(sub)
        if role == "officer":
            self._publish_duty()
        return sub

    def unsubscribe(self, sub: Subscriber) -> None:
        if sub in self.subscribers:
            self.subscribers.remove(sub)
            if sub.role == "officer":
                self._publish_duty()

    # Publishing

    def publish_incident(self, incident: Incident) -> None:
        data = to_json(incident)
        for sub in self.subscribers:
            if sub.role != "officer":
                sub.queue.put_nowait({"type": "incident", "incident": data})
                continue
            assignment = incident.assignment(sub.agency)
            if assignment and assignment.status == "ringing":
                card = ring_card(incident, sub.agency)
                if sub.ringing.get(incident.id) != card:
                    sub.ringing[incident.id] = card
                    sub.queue.put_nowait({"type": "ring", "incident": data})
            elif incident.id in sub.ringing:
                del sub.ringing[incident.id]
                sub.queue.put_nowait({
                    "type": "ring_stop",
                    "incident_id": incident.id,
                    "reason": "unanswered" if assignment.status == "unanswered" else "taken",
                    "taken_by": assignment.responder,
                })

    def publish_reset(self) -> None:
        """After the store is cleared: dashboards get an empty snapshot, ringing phones stop."""
        snapshot = {"type": "snapshot", "incidents": [], "responders": self.responders()}
        for sub in self.subscribers:
            if sub.role != "officer":
                sub.queue.put_nowait(snapshot)
                continue
            for incident_id in list(sub.ringing):
                sub.queue.put_nowait({"type": "ring_stop", "incident_id": incident_id, "reason": "reset", "taken_by": None})
            sub.ringing.clear()

    def _publish_duty(self) -> None:
        message = {"type": "duty", "responders": self.responders()}
        for sub in self.subscribers:
            if sub.role != "officer":
                sub.queue.put_nowait(message)

    async def stream(self, sub: Subscriber) -> AsyncIterator[str]:
        """SSE body for one subscriber. Unsubscribes when the client goes away."""
        try:
            while True:
                try:
                    message = await asyncio.wait_for(sub.queue.get(), self.keepalive_s)
                except TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                yield f"data: {json.dumps(message)}\n\n"
        finally:
            self.unsubscribe(sub)
