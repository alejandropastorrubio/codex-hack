"""Dispatching agencies to incidents: ringing on-duty responders, timeouts and claims."""

import asyncio
from collections.abc import Awaitable, Callable

from codex_hack.events import Broadcaster
from codex_hack.incidents import Assignment, Incident, IncidentStore

OnUnanswered = Callable[[Incident, Assignment], Awaitable[None]]


class Dispatcher:
    def __init__(
        self, store: IncidentStore, broadcaster: Broadcaster, ring_timeout_s: float = 90.0,
        on_unanswered: OnUnanswered | None = None,
    ) -> None:
        self.store = store
        self.broadcaster = broadcaster
        self.ring_timeout_s = ring_timeout_s
        self.on_unanswered = on_unanswered
        self._timers: dict[tuple[str, str], asyncio.Task] = {}

    def dispatch(self, incident_id: str, agency: str, requested_by: dict | None = None) -> tuple[Assignment, bool]:
        """Ring the agency's on-duty responders. Returns (assignment, created); never dispatches twice."""
        existing = self.store.get(incident_id).assignment(agency)
        if existing:
            return existing, False
        status = "ringing" if self.broadcaster.on_duty(agency) else "no_unit"
        assignment = self.store.add_assignment(incident_id, agency, status, requested_by)
        if status == "ringing":
            self._start_timer(incident_id, agency)
        return assignment, True

    def claim(self, incident_id: str, agency: str, responder: str) -> Assignment:
        """First answer wins. Raises KeyError (unknown) or NotRinging (taken or finished)."""
        assignment = self.store.claim(incident_id, agency, responder)
        self._cancel(incident_id, agency)
        return assignment

    def release(self, incident_id: str, agency: str) -> None:
        """The claimed call could not be set up: ring again."""
        self.store.update_assignment(incident_id, agency, status="ringing", responder=None)
        self._start_timer(incident_id, agency)

    def reset(self) -> None:
        """Cancel every ring timer (a new demo run)."""
        for key in list(self._timers):
            self._cancel(*key)

    def _start_timer(self, incident_id: str, agency: str) -> None:
        self._cancel(incident_id, agency)
        self._timers[(incident_id, agency)] = asyncio.get_running_loop().create_task(
            self._expire(incident_id, agency)
        )

    def _cancel(self, incident_id: str, agency: str) -> None:
        timer = self._timers.pop((incident_id, agency), None)
        if timer and timer is not asyncio.current_task():
            timer.cancel()

    async def _expire(self, incident_id: str, agency: str) -> None:
        await asyncio.sleep(self.ring_timeout_s)
        self._timers.pop((incident_id, agency), None)
        incident = self.store.get(incident_id)
        if incident.assignment(agency).status != "ringing":
            return
        assignment = self.store.update_assignment(incident_id, agency, status="unanswered")
        if self.on_unanswered:
            await self.on_unanswered(incident, assignment)
