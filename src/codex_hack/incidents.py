"""In-memory incident state for FloodLink (add-officer-dispatch, design decision 2).

One process holds every incident. The server is the only writer: tool handlers,
the dispatcher and the sidebands call this store, and every change calls the
publish hook with the full incident, ready for the SSE broadcaster
(design decision 6: ``{"type": "incident", "incident": {...}}``).

Rules kept here, from docs/floodlink-context.md §5:
- A linked report updates the incident's summary and injuries (newest wins) and
  keeps the location, but each report also keeps the details its caller gave,
  so nothing a caller said is silently lost.
- Status only moves forward along the assignment state machine; an accepted
  assignment never goes back. Nothing here ever shows "rescued".
- Unknown stays unknown: ``eta_minutes`` and ``responder`` are None until a
  responder says them.
"""

from __future__ import annotations

import copy
import threading
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal

IncidentType = Literal["flood", "fire", "medical", "crime", "traffic", "other"]
INCIDENT_TYPES: tuple[str, ...] = ("flood", "fire", "medical", "crime", "traffic", "other")

Agency = Literal["police", "ambulance", "fire"]
AGENCIES: tuple[str, ...] = ("police", "ambulance", "fire")

Status = Literal["ringing", "in_briefing", "accepted", "declined", "unanswered", "no_unit"]
STATUSES: tuple[str, ...] = ("ringing", "in_briefing", "accepted", "declined", "unanswered", "no_unit")

Role = Literal["caller", "agent", "responder"]
ROLES: tuple[str, ...] = ("caller", "agent", "responder")

# Allowed status moves. in_briefing -> ringing is the revert when creating the briefing call fails.
TRANSITIONS: dict[str, set[str]] = {
    "ringing": {"in_briefing", "unanswered"},
    "in_briefing": {"accepted", "declined", "ringing"},
    "accepted": set(),
    "declined": set(),
    "unanswered": set(),
    "no_unit": set(),
}

Publish = Callable[[dict[str, Any]], None]


class IncidentError(ValueError):
    """Bad input or an action that is not allowed in the current state."""


class NotFound(IncidentError):
    """Unknown incident, assignment or call."""


class Conflict(IncidentError):
    """The action is valid but the state does not allow it (for example, claiming a taken assignment)."""


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _check(value: str, allowed: tuple[str, ...], name: str) -> str:
    if value not in allowed:
        raise IncidentError(f"{name} must be one of {', '.join(allowed)}; got {value!r}")
    return value


@dataclass
class Line:
    role: Role
    text: str
    item_id: str


@dataclass
class ReportDetails:
    """What this caller said, kept even after a later report replaces the incident summary."""

    location: str
    summary: str
    injuries: str
    callback_number: str | None = None


@dataclass
class Report:
    call_id: str
    reported_at: str
    connected: bool = True
    transcript: list[Line] = field(default_factory=list)
    details: ReportDetails | None = None


@dataclass
class RequestedBy:
    name: str
    agency: Agency
    reason: str


@dataclass
class Assignment:
    agency: Agency
    status: Status
    dispatched_at: str
    responder: str | None = None
    eta_minutes: int | None = None
    reason: str | None = None
    requested_by: RequestedBy | None = None
    briefing_call_id: str | None = None
    transcript: list[Line] = field(default_factory=list)


@dataclass
class Incident:
    id: str
    type: IncidentType
    location: str
    summary: str
    injuries: str
    created_at: str
    updated_at: str
    callback_numbers: list[str] = field(default_factory=list)
    reports: list[Report] = field(default_factory=list)
    assignments: list[Assignment] = field(default_factory=list)

    def assignment(self, agency: str) -> Assignment | None:
        return next((a for a in self.assignments if a.agency == agency), None)


def incident_json(incident: Incident, include_private: bool = False) -> dict[str, Any]:
    """The incident as in the event contract (design decision 6).

    Callback numbers are private (context §5): left out unless include_private.
    ``briefing_call_id`` is server-internal and never published.
    """
    data = asdict(incident)
    if not include_private:
        data["callback_numbers"] = []
        for r in data["reports"]:
            if r["details"]:
                r["details"]["callback_number"] = None
    for a in data["assignments"]:
        a.pop("briefing_call_id", None)
    return data


class IncidentStore:
    """All incidents in memory. Every method that changes state publishes the incident."""

    def __init__(self, publish: Publish | None = None, clock: Callable[[], str] = now_iso) -> None:
        self._publish = publish
        self._clock = clock
        self._incidents: dict[str, Incident] = {}
        self._report_of_call: dict[str, str] = {}  # caller call id -> incident id
        self._briefing_of_call: dict[str, tuple[str, str]] = {}  # briefing call id -> (incident id, agency)
        self._lock = threading.RLock()
        self._next = 1

    # --- helpers ----------------------------------------------------------------

    def _get(self, incident_id: str) -> Incident:
        try:
            return self._incidents[incident_id]
        except KeyError:
            raise NotFound(f"unknown incident {incident_id!r}") from None

    def _assignment(self, incident: Incident, agency: str) -> Assignment:
        _check(agency, AGENCIES, "agency")
        a = incident.assignment(agency)
        if a is None:
            raise NotFound(f"{incident.id} has no {agency} assignment")
        return a

    def _changed(self, incident: Incident) -> dict[str, Any]:
        incident.updated_at = self._clock()
        snapshot = incident_json(incident)
        if self._publish is not None:
            self._publish({"type": "incident", "incident": copy.deepcopy(snapshot)})
        return snapshot

    def _report_for_call(self, incident: Incident, call_id: str) -> Report | None:
        return next((r for r in incident.reports if r.call_id == call_id), None)

    # --- reports ----------------------------------------------------------------

    def report(
        self,
        call_id: str,
        incident_type: str,
        location: str,
        summary: str,
        injuries: str,
        callback_number: str | None = None,
        same_incident_id: str | None = None,
    ) -> tuple[Literal["new", "linked", "updated"], dict[str, Any]]:
        """Handle ``report_incident`` from an intake call.

        - First report on this call, no ``same_incident_id``: create an incident ("new").
        - ``same_incident_id``: add this call as a further report and merge details ("linked").
        - The same call reports again: update that call's report and its incident ("updated").
        Dispatching is the caller's job: only a "new" result needs a first agency.
        """
        _check(incident_type, INCIDENT_TYPES, "incident_type")
        if not call_id.strip():
            raise IncidentError("call_id is required")
        if not location.strip():
            raise IncidentError("location is required")
        details = ReportDetails(location.strip(), summary.strip(), injuries.strip(), (callback_number or "").strip() or None)

        with self._lock:
            existing_id = self._report_of_call.get(call_id)
            if existing_id is not None:
                incident = self._get(existing_id)
                report = self._report_for_call(incident, call_id)
                assert report is not None
                report.details = details
                self._merge(incident, details, keep_location=len(incident.reports) > 1)
                return "updated", self._changed(incident)

            if same_incident_id:
                incident = self._get(same_incident_id)
                incident.reports.append(Report(call_id=call_id, reported_at=self._clock(), details=details))
                self._report_of_call[call_id] = incident.id
                self._merge(incident, details, keep_location=True)
                return "linked", self._changed(incident)

            stamp = self._clock()
            incident = Incident(
                id=f"INC-{self._next}",
                type=incident_type,  # type: ignore[arg-type]
                location=details.location,
                summary=details.summary,
                injuries=details.injuries,
                created_at=stamp,
                updated_at=stamp,
                reports=[Report(call_id=call_id, reported_at=stamp, details=details)],
            )
            if details.callback_number:
                incident.callback_numbers.append(details.callback_number)
            self._next += 1
            self._incidents[incident.id] = incident
            self._report_of_call[call_id] = incident.id
            return "new", self._changed(incident)

    @staticmethod
    def _merge(incident: Incident, details: ReportDetails, keep_location: bool) -> None:
        """Newest summary and injuries win (design decision 4); the location is kept on a link."""
        if details.summary:
            incident.summary = details.summary
        if details.injuries:
            incident.injuries = details.injuries
        if not keep_location and details.location:
            incident.location = details.location
        if details.callback_number and details.callback_number not in incident.callback_numbers:
            incident.callback_numbers.append(details.callback_number)

    def append_line(self, call_id: str, role: str, text: str, item_id: str) -> dict[str, Any] | None:
        """Add a transcript line to the report or briefing that owns this call.

        A line with an item_id already present replaces that line's text, so a
        streamed transcript can be updated in place. Returns None for a call
        that is not tied to an incident yet (an intake call before its report).
        """
        _check(role, ROLES, "role")
        with self._lock:
            transcript = self._transcript_for_call(call_id)
            if transcript is None:
                return None
            incident, lines = transcript
            for line in lines:
                if line.item_id == item_id:
                    line.text = text
                    break
            else:
                lines.append(Line(role=role, text=text, item_id=item_id))  # type: ignore[arg-type]
            return self._changed(incident)

    def _transcript_for_call(self, call_id: str) -> tuple[Incident, list[Line]] | None:
        if call_id in self._report_of_call:
            incident = self._get(self._report_of_call[call_id])
            report = self._report_for_call(incident, call_id)
            return (incident, report.transcript) if report else None
        if call_id in self._briefing_of_call:
            incident_id, agency = self._briefing_of_call[call_id]
            incident = self._get(incident_id)
            return incident, self._assignment(incident, agency).transcript
        return None

    def mark_disconnected(self, call_id: str) -> dict[str, Any] | None:
        """The caller's sideband closed. Unknown calls are ignored (they never reported)."""
        with self._lock:
            incident_id = self._report_of_call.get(call_id)
            if incident_id is None:
                return None
            incident = self._get(incident_id)
            report = self._report_for_call(incident, call_id)
            if report is None or not report.connected:
                return None
            report.connected = False
            return self._changed(incident)

    def connected_caller_calls(self, incident_id: str) -> list[str]:
        """Call ids of callers still on the line, for relaying decisions (design decision 5)."""
        with self._lock:
            return [r.call_id for r in self._get(incident_id).reports if r.connected]

    # --- assignments ------------------------------------------------------------

    def add_assignment(
        self,
        incident_id: str,
        agency: str,
        status: Literal["ringing", "no_unit"],
        requested_by: RequestedBy | dict[str, str] | None = None,
    ) -> tuple[bool, dict[str, Any]]:
        """Dispatch an agency. Returns (created, incident). At most one assignment per agency:
        if that agency already has one, nothing changes and created is False."""
        _check(agency, AGENCIES, "agency")
        if status not in ("ringing", "no_unit"):
            raise IncidentError("a new assignment starts as ringing or no_unit")
        if isinstance(requested_by, dict):
            requested_by = RequestedBy(
                name=requested_by["name"], agency=_check(requested_by["agency"], AGENCIES, "requested_by.agency"),  # type: ignore[arg-type]
                reason=requested_by.get("reason", ""),
            )
        with self._lock:
            incident = self._get(incident_id)
            if incident.assignment(agency) is not None:
                return False, incident_json(incident)
            incident.assignments.append(
                Assignment(agency=agency, status=status, dispatched_at=self._clock(), requested_by=requested_by)  # type: ignore[arg-type]
            )
            return True, self._changed(incident)

    def _move(self, assignment: Assignment, to: str) -> None:
        if to not in TRANSITIONS[assignment.status]:
            raise Conflict(f"{assignment.agency} is {assignment.status}, cannot become {to}")
        assignment.status = to  # type: ignore[assignment]

    def claim(self, incident_id: str, agency: str, responder: str) -> dict[str, Any]:
        """A responder pressed Answer. Only a ringing assignment can be claimed, so two
        answers can never both win: the second gets Conflict (HTTP 409)."""
        if not responder.strip():
            raise IncidentError("responder name is required")
        with self._lock:
            incident = self._get(incident_id)
            a = self._assignment(incident, agency)
            self._move(a, "in_briefing")
            a.responder = responder.strip()
            return self._changed(incident)

    def attach_briefing(self, incident_id: str, agency: str, call_id: str) -> dict[str, Any]:
        """Tie the briefing call to its assignment, so transcript lines route to it."""
        with self._lock:
            incident = self._get(incident_id)
            a = self._assignment(incident, agency)
            if a.status != "in_briefing":
                raise Conflict(f"{agency} is {a.status}, not in_briefing")
            a.briefing_call_id = call_id
            self._briefing_of_call[call_id] = (incident_id, agency)
            return self._changed(incident)

    def revert_claim(self, incident_id: str, agency: str) -> dict[str, Any]:
        """Creating the briefing call failed (HTTP 502): ring again."""
        with self._lock:
            incident = self._get(incident_id)
            a = self._assignment(incident, agency)
            self._move(a, "ringing")
            a.responder = None
            if a.briefing_call_id:
                self._briefing_of_call.pop(a.briefing_call_id, None)
                a.briefing_call_id = None
            return self._changed(incident)

    def mark_unanswered(self, incident_id: str, agency: str) -> dict[str, Any] | None:
        """The ring timed out. Returns None if the assignment was claimed in the meantime."""
        with self._lock:
            incident = self._get(incident_id)
            a = self._assignment(incident, agency)
            if a.status != "ringing":
                return None
            self._move(a, "unanswered")
            return self._changed(incident)

    def record_decision(
        self,
        incident_id: str,
        agency: str,
        decision: Literal["accept", "decline"],
        eta_minutes: int | None = None,
        reason: str | None = None,
    ) -> dict[str, Any]:
        """``record_response`` from a briefing. Accept needs an arrival time the responder gave;
        the store never makes one up."""
        if decision not in ("accept", "decline"):
            raise IncidentError("decision must be accept or decline")
        if decision == "accept":
            if isinstance(eta_minutes, bool) or not isinstance(eta_minutes, int) or not 0 < eta_minutes <= 600:
                raise IncidentError("accept needs eta_minutes as the responder said it (1-600)")
        with self._lock:
            incident = self._get(incident_id)
            a = self._assignment(incident, agency)
            self._move(a, "accepted" if decision == "accept" else "declined")
            if decision == "accept":
                a.eta_minutes = eta_minutes
            a.reason = (reason or "").strip() or None
            return self._changed(incident)

    def briefing_target(self, call_id: str) -> tuple[str, str] | None:
        """(incident id, agency) for a briefing call, so its tools act only on their own assignment."""
        with self._lock:
            return self._briefing_of_call.get(call_id)

    def incident_of_call(self, call_id: str) -> str | None:
        with self._lock:
            return self._report_of_call.get(call_id)

    # --- reads ------------------------------------------------------------------

    def get(self, incident_id: str, include_private: bool = False) -> dict[str, Any]:
        with self._lock:
            return incident_json(self._get(incident_id), include_private)

    def snapshot(self) -> list[dict[str, Any]]:
        """Every incident, oldest first, as JSON-ready dicts (for the dashboard's first event)."""
        with self._lock:
            return [incident_json(i) for i in self._incidents.values()]

    def open_incidents(self) -> list[dict[str, Any]]:
        """The short list for the intake instructions (design decision 3):
        id, type, location, summary and report count."""
        with self._lock:
            return [
                {"id": i.id, "type": i.type, "location": i.location, "summary": i.summary,
                 "reports": len(i.reports)}
                for i in self._incidents.values()
            ]

    def reset(self) -> None:
        with self._lock:
            self._incidents.clear()
            self._report_of_call.clear()
            self._briefing_of_call.clear()
            self._next = 1
