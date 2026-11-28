"""In-memory incident state: incidents, the calls that reported them, and one assignment per agency."""

from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Literal

Agency = Literal["police", "rescue"]
AGENCIES: tuple[Agency, ...] = ("police", "rescue")
AGENCY_LABELS = {"police": "Police (191)", "rescue": "Rescue center (199)"}
INCIDENT_TYPES = ("flood", "fire", "medical", "crime", "traffic", "other")
FINAL_STATUSES = {"accepted", "declined", "handed_over", "unanswered", "no_unit"}


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def minutes_since(timestamp: str) -> int:
    return max(0, int((datetime.now(UTC) - datetime.fromisoformat(timestamp)).total_seconds() // 60))


@dataclass
class Line:
    role: str  # caller | agent | responder
    text: str
    item_id: str


@dataclass
class Report:
    call_id: str
    reported_at: str
    connected: bool = True
    transcript: list[Line] = field(default_factory=list)
    # What this caller said, kept even when a newer report replaces the incident summary.
    caller_name: str | None = None
    summary: str = ""
    injuries: str = ""


@dataclass
class Assignment:
    agency: str
    status: str  # ringing | in_briefing | accepted | declined | handed_over | unanswered | no_unit
    dispatched_at: str
    responder: str | None = None
    eta_minutes: int | None = None
    accepted_at: str | None = None
    reason: str | None = None
    handed_to: str | None = None  # agency this responder passed the incident to
    requested_by: dict | None = None  # {name, agency, reason}
    briefing_call_id: str | None = None
    transcript: list[Line] = field(default_factory=list)


@dataclass
class Incident:
    id: str
    type: str
    location: str
    summary: str
    injuries: str
    created_at: str
    updated_at: str
    reports: list[Report] = field(default_factory=list)
    assignments: list[Assignment] = field(default_factory=list)

    def assignment(self, agency: str) -> Assignment | None:
        return next((a for a in self.assignments if a.agency == agency), None)


class NotRinging(Exception):
    """The assignment exists but cannot be claimed (already taken, finished or timed out)."""


def _visible(lines: list[Line]) -> list[dict]:
    return [asdict(line) for line in lines if line.text]


def to_json(incident: Incident) -> dict:
    data = asdict(incident)
    data["reports"] = [
        {**{k: v for k, v in asdict(r).items() if k != "transcript"}, "transcript": _visible(r.transcript)}
        for r in incident.reports
    ]
    data["assignments"] = [
        {
            **{k: v for k, v in asdict(a).items() if k not in ("transcript", "briefing_call_id")},
            "transcript": _visible(a.transcript),
        }
        for a in incident.assignments
    ]
    return data


def _upsert(lines: list[Line], role: str, text: str, item_id: str) -> None:
    """Insert or fill a line, keeping the position where the turn started."""
    for line in lines:
        if line.item_id == item_id:
            line.text = text
            return
    lines.append(Line(role=role, text=text, item_id=item_id))


class IncidentStore:
    def __init__(self, publish: Callable[[Incident], None] | None = None) -> None:
        self.incidents: dict[str, Incident] = {}
        self._publish = publish or (lambda incident: None)
        self._pending: dict[str, list[Line]] = {}  # caller lines spoken before the report exists
        self._calls: dict[str, tuple[str, str | None]] = {}  # call_id -> (incident_id, agency or None for caller)
        self._counter = 0

    def reset(self) -> None:
        """Forget every incident and call, and number from INC-1 again (a new demo run)."""
        self.incidents.clear()
        self._pending.clear()
        self._calls.clear()
        self._counter = 0

    # Lookups

    def get(self, incident_id: str) -> Incident | None:
        return self.incidents.get(incident_id)

    def snapshot(self) -> list[dict]:
        return [to_json(i) for i in reversed(self.incidents.values())]

    def open_incidents(self, limit: int = 5) -> list[Incident]:
        return list(reversed(self.incidents.values()))[:limit]

    def incident_for_call(self, call_id: str) -> tuple[Incident, str | None] | None:
        ref = self._calls.get(call_id)
        if not ref:
            return None
        return self.incidents[ref[0]], ref[1]

    def report_for_call(self, call_id: str) -> tuple[Incident, Report] | None:
        found = self.incident_for_call(call_id)
        if not found or found[1] is not None:
            return None
        incident = found[0]
        return incident, next(r for r in incident.reports if r.call_id == call_id)

    # Mutations (each publishes the incident it changed)

    def _changed(self, incident: Incident) -> Incident:
        incident.updated_at = now()
        self._publish(incident)
        return incident

    def _attach_report(
        self, incident: Incident, call_id: str, *, summary: str = "", injuries: str = "",
        caller_name: str | None = None,
    ) -> None:
        report = Report(
            call_id=call_id, reported_at=now(), transcript=self._pending.pop(call_id, []),
            caller_name=caller_name or None, summary=summary, injuries=injuries,
        )
        incident.reports.append(report)
        self._calls[call_id] = (incident.id, None)

    @staticmethod
    def _set_report_details(
        report: Report, *, summary: str | None = None, injuries: str | None = None,
        caller_name: str | None = None,
    ) -> None:
        if summary:
            report.summary = summary
        if injuries:
            report.injuries = injuries
        if caller_name:
            report.caller_name = caller_name

    def create(
        self, *, call_id: str, type: str, location: str, summary: str, injuries: str,
        caller_name: str | None = None,
    ) -> Incident:
        self._counter += 1
        ts = now()
        incident = Incident(
            id=f"INC-{self._counter}", type=type, location=location, summary=summary,
            injuries=injuries, created_at=ts, updated_at=ts,
        )
        self.incidents[incident.id] = incident
        self._attach_report(incident, call_id, summary=summary, injuries=injuries, caller_name=caller_name)
        return self._changed(incident)

    def update_details(
        self, incident_id: str, *, summary: str | None = None, injuries: str | None = None,
        location: str | None = None,
    ) -> Incident:
        incident = self.incidents[incident_id]
        if summary:
            incident.summary = summary
        if injuries:
            incident.injuries = injuries
        if location:
            incident.location = location
        return self._changed(incident)

    def link_report(
        self, incident_id: str, *, call_id: str, summary: str, injuries: str,
        caller_name: str | None = None,
    ) -> Incident:
        """Add a further report to an open incident. The location stays as first reported.

        The incident summary and injuries become the newest report's (design decision 4), and every
        report keeps its own, so the briefing still has what earlier callers said."""
        incident = self.incidents[incident_id]
        existing = next((r for r in incident.reports if r.call_id == call_id), None)
        if existing:
            self._set_report_details(existing, summary=summary, injuries=injuries, caller_name=caller_name)
        else:
            self._attach_report(incident, call_id, summary=summary, injuries=injuries, caller_name=caller_name)
        return self.update_details(incident_id, summary=summary, injuries=injuries)

    def update_report(
        self, call_id: str, *, summary: str | None = None, injuries: str | None = None,
        caller_name: str | None = None,
    ) -> Incident:
        """The same caller reported again (to add their name or new facts). Only that caller's own report
        changes here; the server decides separately what reaches the incident summary (update_details)."""
        incident, report = self.report_for_call(call_id)
        self._set_report_details(report, summary=summary, injuries=injuries, caller_name=caller_name)
        return self._changed(incident)

    def append_line(self, call_id: str, role: str, text: str, item_id: str) -> None:
        found = self.incident_for_call(call_id)
        if not found:
            _upsert(self._pending.setdefault(call_id, []), role, text, item_id)
            return
        incident, agency = found
        if agency is None:
            report = next(r for r in incident.reports if r.call_id == call_id)
            _upsert(report.transcript, role, text, item_id)
        else:
            _upsert(incident.assignment(agency).transcript, role, text, item_id)
        self._changed(incident)

    def add_assignment(
        self, incident_id: str, agency: str, status: str, requested_by: dict | None = None
    ) -> Assignment:
        incident = self.incidents[incident_id]
        existing = incident.assignment(agency)
        if existing:
            return existing
        assignment = Assignment(agency=agency, status=status, dispatched_at=now(), requested_by=requested_by)
        incident.assignments.append(assignment)
        self._changed(incident)
        return assignment

    def update_assignment(self, incident_id: str, agency: str, **fields) -> Assignment:
        incident = self.incidents[incident_id]
        assignment = incident.assignment(agency)
        for key, value in fields.items():
            setattr(assignment, key, value)
        self._changed(incident)
        return assignment

    def claim(self, incident_id: str, agency: str, responder: str) -> Assignment:
        incident = self.incidents.get(incident_id)
        assignment = incident.assignment(agency) if incident else None
        if assignment is None:
            raise KeyError(f"{incident_id}/{agency}")
        if assignment.status != "ringing":
            raise NotRinging(assignment.status)
        assignment.status = "in_briefing"
        assignment.responder = responder
        self._changed(incident)
        return assignment

    def register_briefing(self, incident_id: str, agency: str, call_id: str) -> None:
        self._calls[call_id] = (incident_id, agency)
        self.update_assignment(incident_id, agency, briefing_call_id=call_id)

    def mark_disconnected(self, call_id: str) -> None:
        self._pending.pop(call_id, None)
        found = self.report_for_call(call_id)
        if found:
            incident, report = found
            report.connected = False
            self._changed(incident)
