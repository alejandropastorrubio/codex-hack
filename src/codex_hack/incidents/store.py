"""Match call reports to incidents and keep the live incident list."""

from __future__ import annotations

import threading
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from .briefing import make_briefing
from .classify import classify
from .geocode import distance_m, locate
from .models import (
    CallReport,
    Classification,
    Incident,
    IngestedReport,
    IngestResult,
    Location,
)

MERGE_RADIUS_M = 500.0
MERGE_WINDOW = timedelta(minutes=30)

Classifier = Callable[[CallReport], Classification]
Locator = Callable[[str], Location]


class IncidentStore:
    """In-memory incidents for one process. Safe to call from several threads."""

    def __init__(self, classifier: Classifier = classify, locator: Locator = locate) -> None:
        self._classify = classifier
        self._locate = locator
        self._incidents: dict[str, Incident] = {}
        self._lock = threading.Lock()
        self._next_id = 1

    # --- ingest ---------------------------------------------------------------

    def ingest(self, report: CallReport | dict[str, Any]) -> IngestResult:
        if isinstance(report, dict):
            report = CallReport.from_dict(report)
        # Slow steps (model, network) happen outside the lock.
        classification = self._classify(report)
        location = self._locate(report.location)
        item = IngestedReport(report=report, classification=classification, location=location)

        with self._lock:
            incident = self._find_match(item)
            status = "joined"
            if incident is None:
                incident = self._open(item)
                status = "new"
            else:
                incident.reports.append(item)
            return IngestResult(
                status=status,
                incident_id=incident.id,
                caller_count=incident.caller_count,
                category=incident.category,
                colour=incident.colour,
                location_confirmed=location.confirmed,
                classification_source=classification.source,
            )

    def _find_match(self, item: IngestedReport) -> Incident | None:
        loc = item.location
        if not loc.confirmed:
            return None
        best: tuple[float, Incident] | None = None
        for incident in self._incidents.values():
            if incident.category != item.classification.category or incident.location_unconfirmed:
                continue
            if abs(item.report.received_at - incident.latest_report_at) > MERGE_WINDOW:
                continue
            d = distance_m(loc.lat, loc.lon, incident.lat, incident.lon)  # type: ignore[arg-type]
            if d <= MERGE_RADIUS_M and (best is None or d < best[0]):
                best = (d, incident)
        return best[1] if best else None

    def _open(self, item: IngestedReport) -> Incident:
        incident_id = f"INC-{self._next_id:03d}"
        self._next_id += 1
        incident = Incident(
            id=incident_id,
            category=item.classification.category,
            lat=item.location.lat,
            lon=item.location.lon,
            place_name=item.location.place_name,
            location_spoken=item.report.location,
            reports=[item],
        )
        self._incidents[incident_id] = incident
        return incident

    # --- read -----------------------------------------------------------------

    def get(self, incident_id: str) -> Incident:
        return self._incidents[incident_id]

    def briefing(self, incident_id: str, now: datetime | None = None) -> str:
        with self._lock:
            incident = self._incidents[incident_id]
            return make_briefing(incident, now or _now_like(incident.first_report_at))

    def list_incidents(self, now: datetime | None = None) -> list[dict[str, Any]]:
        """All incidents as JSON-ready dicts, newest first."""
        with self._lock:
            incidents = sorted(self._incidents.values(), key=lambda i: i.latest_report_at, reverse=True)
            return [incident_to_dict(i, now or _now_like(i.first_report_at)) for i in incidents]

    def reset(self) -> None:
        with self._lock:
            self._incidents.clear()
            self._next_id = 1


def _now_like(reference: datetime) -> datetime:
    return datetime.now(reference.tzinfo)


def incident_to_dict(incident: Incident, now: datetime) -> dict[str, Any]:
    return {
        "id": incident.id,
        "category": incident.category,
        "colour": incident.colour,
        "severity": incident.severity,
        "lat": incident.lat,
        "lon": incident.lon,
        "place_name": incident.place_name,
        "location_spoken": incident.location_spoken,
        "location_unconfirmed": incident.location_unconfirmed,
        "caller_count": incident.caller_count,
        "call_ids": incident.call_ids,
        "first_report_at": incident.first_report_at.isoformat(),
        "latest_report_at": incident.latest_report_at.isoformat(),
        "trapped": incident.trapped,
        "injured": incident.injured,
        "people_details": incident.people_details,
        "callers": [
            {
                "call_id": r.report.call_id,
                "name": r.report.caller_name,
                "what": r.report.what,
                "location": r.report.location,
                "people": r.report.people,
                "received_at": r.report.received_at.isoformat(),
                "classification_source": r.classification.source,
            }
            for r in incident.reports
        ],
        "briefing": make_briefing(incident, now),
    }
