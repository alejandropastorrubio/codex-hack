"""Link call reports into incidents, combine their facts, keep the live incident list.

Linking (FloodLink context §5.1, unvalidated demo heuristics):
- Auto-link only on strong evidence: the same named building, the same hazard,
  and within LINK_WINDOW of the incident's latest report.
- Nearby (within LINK_RADIUS_M) without a confirmed same building: open a new
  incident flagged as a possible duplicate, for the operator to merge or not.
- A different named building, or an unconfirmed location, never auto-links.
- Counts are never summed. Disagreements stay visible as conflicts.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from .briefing import make_briefing
from .classify import extract
from .geocode import distance_m, locate
from .models import (
    CallReport,
    Count,
    Extraction,
    Incident,
    IngestedReport,
    IngestResult,
    Location,
)

LINK_RADIUS_M = 200.0
LINK_WINDOW = timedelta(minutes=60)

Extractor = Callable[[CallReport], Extraction]
Locator = Callable[[str], Location]


class IncidentStore:
    """In-memory incidents for one process. Safe to call from several threads."""

    def __init__(self, extractor: Extractor = extract, locator: Locator = locate) -> None:
        self._extract = extractor
        self._locate = locator
        self._incidents: dict[str, Incident] = {}
        self._by_call: dict[str, IngestResult] = {}
        self._lock = threading.Lock()
        self._next_incident = 1
        self._next_report = 1

    # --- ingest ---------------------------------------------------------------

    def ingest(self, report: CallReport | dict[str, Any]) -> IngestResult:
        if isinstance(report, dict):
            report = CallReport.from_dict(report)
        with self._lock:
            if report.call_id in self._by_call:  # repeated webhook: same answer, no duplicate
                return self._by_call[report.call_id]
        # The slow step (model) happens outside the lock.
        extraction = self._extract(report)
        location = self._locate(report.location)

        with self._lock:
            if report.call_id in self._by_call:
                return self._by_call[report.call_id]
            report_id = f"RPT-{self._next_report:03d}"
            self._next_report += 1
            incident, reason, duplicate_of = self._find_link(report, extraction, location)
            if incident is None:
                incident = self._open(report, extraction, location, duplicate_of)
                status = "new"
            else:
                incident.version += 1
                status = "linked"
            incident.reports.append(IngestedReport(report_id, report, extraction, location, reason))
            facts = summarise(incident)
            result = IngestResult(
                status=status,
                report_id=report_id,
                incident_id=incident.id,
                incident_version=incident.version,
                report_count=incident.report_count,
                category=incident.category,
                colour=incident.colour,
                priority=facts["priority"],
                possible_duplicate_of=incident.possible_duplicate_of,
                location_confirmed=location.confirmed,
                extraction_source=extraction.source,
                reason=reason,
            )
            self._by_call[report.call_id] = result
            return result

    def _find_link(self, report: CallReport, ex: Extraction, loc: Location) -> tuple[Incident | None, str, str | None]:
        if not loc.confirmed:
            return None, "new: location not confirmed, so it is never linked automatically", None

        same_building: list[tuple[timedelta, Incident]] = []
        nearby: list[tuple[float, Incident]] = []
        different_building: list[tuple[float, Incident]] = []
        for inc in self._incidents.values():
            if inc.status != "open" or inc.category != ex.category:
                continue
            gap = abs(report.received_at - inc.latest_report_at)
            if gap > LINK_WINDOW:
                continue
            located = [r.location for r in inc.reports if r.location.confirmed]
            if not located:
                continue
            if loc.is_building and any(l.place_id == loc.place_id for l in located):
                same_building.append((gap, inc))
                continue
            d = min(distance_m(loc.lat, loc.lon, l.lat, l.lon) for l in located)  # type: ignore[arg-type]
            if d > LINK_RADIUS_M:
                continue
            other_buildings = {l.place_id for l in located if l.is_building}
            if loc.is_building and other_buildings and loc.place_id not in other_buildings:
                different_building.append((d, inc))
            else:
                nearby.append((d, inc))

        if same_building:
            gap, inc = min(same_building, key=lambda x: x[0])
            minutes = int(gap.total_seconds() // 60)
            return inc, (
                f"linked to {inc.id}: same building ({loc.place_name}), same hazard ({ex.category}), "
                f"{minutes} min after its latest report"
            ), None
        if nearby:
            d, inc = min(nearby, key=lambda x: x[0])
            return None, (
                f"new: {d:.0f} m from {inc.id} but the same building is not confirmed; "
                f"flagged as a possible duplicate for operator review"
            ), inc.id
        if different_building:
            d, inc = min(different_building, key=lambda x: x[0])
            return None, f"new: a different building ({loc.place_name}), {d:.0f} m from {inc.id}", None
        return None, f"new: no open {ex.category} incident within {LINK_RADIUS_M:.0f} m and {int(LINK_WINDOW.total_seconds() // 60)} min", None

    def _open(self, report: CallReport, ex: Extraction, location: Location, duplicate_of: str | None) -> Incident:
        incident_id = f"INC-{self._next_incident:03d}"
        self._next_incident += 1
        incident = Incident(
            id=incident_id,
            category=ex.category,
            location=location,
            location_spoken=report.location,
            possible_duplicate_of=duplicate_of,
        )
        self._incidents[incident_id] = incident
        return incident

    # --- operator actions -----------------------------------------------------

    def merge(self, incident_id: str, into_id: str) -> dict[str, Any]:
        """Operator confirms a possible duplicate: move its reports into another incident."""
        with self._lock:
            src, dst = self._incidents[incident_id], self._incidents[into_id]
            if src is dst or src.status != "open" or dst.status != "open":
                raise ValueError("both incidents must be open and different")
            for r in src.reports:
                dst.reports.append(IngestedReport(
                    r.report_id, r.report, r.extraction, r.location, f"merged from {src.id} by operator"))
            dst.reports.sort(key=lambda r: r.report.received_at)
            dst.version += 1
            src.status, src.merged_into, src.version = "merged", dst.id, src.version + 1
            return incident_to_dict(dst, _now_like(dst.first_report_at))

    # --- read -----------------------------------------------------------------

    def get(self, incident_id: str) -> Incident:
        return self._incidents[incident_id]

    def briefing(self, incident_id: str, now: datetime | None = None) -> dict[str, Any]:
        """A versioned snapshot of the operator briefing, frozen at the time it is read."""
        with self._lock:
            inc = self._incidents[incident_id]
            now = now or _now_like(inc.first_report_at)
            return {
                "incident_id": inc.id,
                "version": inc.version,
                "generated_at": now.isoformat(),
                "text": make_briefing(inc, summarise(inc), now),
            }

    def list_incidents(self, now: datetime | None = None, include_private: bool = False) -> list[dict[str, Any]]:
        """Open incidents as JSON-ready dicts, newest first. Caller names only with include_private."""
        with self._lock:
            incidents = sorted(
                (i for i in self._incidents.values() if i.status == "open"),
                key=lambda i: i.latest_report_at,
                reverse=True,
            )
            return [incident_to_dict(i, now or _now_like(i.first_report_at), include_private) for i in incidents]

    def reset(self) -> None:
        with self._lock:
            self._incidents.clear()
            self._by_call.clear()
            self._next_incident = 1
            self._next_report = 1


def _now_like(reference: datetime) -> datetime:
    return datetime.now(reference.tzinfo)


# --- combining facts ------------------------------------------------------------


def _count_summary(values: list[tuple[str, Count]]) -> dict[str, Any]:
    known = [(rid, v) for rid, v in values if v is not None]
    distinct = sorted({v for _, v in known})
    return {
        "value": distinct[0] if len(distinct) == 1 else None,
        "conflict": len(distinct) > 1,
        "min": distinct[0] if distinct else None,
        "max": distinct[-1] if distinct else None,
        "reports": [{"report_id": rid, "value": v} for rid, v in values],
    }


def summarise(incident: Incident) -> dict[str, Any]:
    reports = incident.reports
    trapped = _count_summary([(r.report_id, r.extraction.trapped) for r in reports])
    injured = _count_summary([(r.report_id, r.extraction.injured) for r in reports])

    vulnerability = [
        {"value": v, "report_id": r.report_id} for r in reports for v in r.extraction.vulnerability
    ]
    access_values = [(r.report_id, r.extraction.access) for r in reports if r.extraction.access != "unknown"]
    access_kinds = {a for _, a in access_values}
    access = {
        "value": "blocked" if "blocked" in access_kinds else ("open" if access_kinds else "unknown"),
        "conflict": len(access_kinds) > 1,
        "reports": [{"report_id": rid, "value": a} for rid, a in access_values],
    }
    water = [{"value": r.extraction.water_level, "report_id": r.report_id} for r in reports if r.extraction.water_level]

    danger = any(r.extraction.immediate_danger for r in reports)
    urgent = danger or (trapped["max"] or 0) > 0 or (injured["max"] or 0) > 0
    return {
        "trapped": trapped,
        "injured": injured,
        "vulnerability": vulnerability,
        "access": access,
        "water_level": water,
        "immediate_danger": danger,
        "priority": "urgent_review" if urgent else "review",
    }


def incident_to_dict(incident: Incident, now: datetime, include_private: bool = False) -> dict[str, Any]:
    facts = summarise(incident)
    loc = incident.location
    return {
        "id": incident.id,
        "version": incident.version,
        "status": incident.status,
        "category": incident.category,
        "colour": incident.colour,
        "priority": facts["priority"],
        "possible_duplicate_of": incident.possible_duplicate_of,
        "location": {
            "lat": loc.lat,
            "lon": loc.lon,
            "place_id": loc.place_id,
            "place_name": loc.place_name,
            "precision": loc.precision,
            "simulated": loc.simulated,
            "unconfirmed": not loc.confirmed,
            "spoken": incident.location_spoken,
        },
        "report_count": incident.report_count,
        "report_ids": [r.report_id for r in incident.reports],
        "first_report_at": incident.first_report_at.isoformat(),
        "latest_report_at": incident.latest_report_at.isoformat(),
        "facts": facts,
        "reports": [
            {
                "report_id": r.report_id,
                "call_id": r.report.call_id,
                "received_at": r.report.received_at.isoformat(),
                "location_spoken": r.report.location,
                "what": r.report.what,
                "people": r.report.people,
                "extraction_source": r.extraction.source,
                "link_reason": r.link_reason,
                "evidence": [{"field": e.field, "quote": e.quote} for e in r.extraction.evidence],
                **({"caller_name": r.report.caller_name} if include_private else {}),
            }
            for r in incident.reports
        ],
        "briefing": {"version": incident.version, "text": make_briefing(incident, facts, now)},
    }
