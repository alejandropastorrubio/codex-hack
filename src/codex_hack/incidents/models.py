"""Data types for FloodLink call reports and incidents.

Unknown is never zero: every count is an int or None (unknown).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal

Category = Literal["flood", "fire", "hazard", "other"]
CATEGORIES: tuple[Category, ...] = ("flood", "fire", "hazard", "other")

COLOURS: dict[str, str] = {
    "flood": "blue",
    "fire": "red",
    "hazard": "yellow",
    "other": "grey",
}

Access = Literal["blocked", "open", "unknown"]
Precision = Literal["exact_address", "street", "landmark", "district", "unknown"]
Vulnerability = Literal["older_adult", "child", "disability", "pregnant", "medical"]
VULNERABILITIES: tuple[Vulnerability, ...] = ("older_adult", "child", "disability", "pregnant", "medical")

# A people count is a number, or None when the caller did not know or did not say.
Count = int | None


class ReportError(ValueError):
    """A call report is missing a required field."""

    def __init__(self, field_name: str, message: str | None = None) -> None:
        self.field = field_name
        super().__init__(message or f"{field_name} is required")


def _parse_time(value: datetime | str) -> datetime:
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError as exc:
            raise ReportError("received_at", f"received_at is not an ISO time: {value!r}") from exc
    if not isinstance(value, datetime):
        raise ReportError("received_at", "received_at must be a datetime or ISO string")
    if value.tzinfo is None:
        # A naive time is the sender's local clock time (the stage laptop).
        value = value.astimezone()
    return value


@dataclass(frozen=True)
class CallReport:
    """One citizen call, as the intake agent hands it over.

    The agent asks one question at a time, so each answer is its own field.
    ``what`` holds anything else the caller said (danger, water, road access).
    """

    call_id: str
    received_at: datetime
    location: str
    what: str = ""
    people: str = ""
    caller_name: str = ""
    transcript: str | None = None

    def __post_init__(self) -> None:
        if not (self.call_id or "").strip():
            raise ReportError("call_id")
        if not (self.location or "").strip():
            raise ReportError("location")
        object.__setattr__(self, "received_at", _parse_time(self.received_at))
        object.__setattr__(self, "location", self.location.strip())
        for name in ("what", "people", "caller_name"):
            object.__setattr__(self, name, (getattr(self, name) or "").strip())

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CallReport:
        if data.get("received_at") is None:
            raise ReportError("received_at")
        return cls(
            call_id=data.get("call_id") or "",
            received_at=data["received_at"],
            location=data.get("location") or "",
            what=data.get("what") or "",
            people=data.get("people") or "",
            caller_name=data.get("caller_name") or "",
            transcript=data.get("transcript"),
        )


@dataclass(frozen=True)
class Evidence:
    field: str
    quote: str


@dataclass(frozen=True)
class Extraction:
    """Facts pulled out of one report. None and "unknown" mean the caller did not say."""

    category: Category
    trapped: Count
    injured: Count
    vulnerability: tuple[Vulnerability, ...]
    access: Access
    water_level: str | None
    immediate_danger: bool
    evidence: tuple[Evidence, ...]
    source: Literal["model", "fallback"]


@dataclass(frozen=True)
class Location:
    lat: float | None
    lon: float | None
    place_id: str | None
    place_name: str | None
    precision: Precision
    simulated: bool = False

    @property
    def confirmed(self) -> bool:
        return self.lat is not None and self.lon is not None

    @property
    def is_building(self) -> bool:
        return self.place_id is not None and self.precision == "exact_address"


UNKNOWN_LOCATION = Location(None, None, None, None, "unknown")


@dataclass(frozen=True)
class IngestedReport:
    report_id: str
    report: CallReport
    extraction: Extraction
    location: Location
    link_reason: str


@dataclass
class Incident:
    id: str
    category: Category
    location: Location
    location_spoken: str
    reports: list[IngestedReport] = field(default_factory=list)
    version: int = 1
    possible_duplicate_of: str | None = None
    status: Literal["open", "merged"] = "open"
    merged_into: str | None = None

    @property
    def colour(self) -> str:
        return COLOURS[self.category]

    @property
    def report_count(self) -> int:
        return len(self.reports)

    @property
    def first_report_at(self) -> datetime:
        return min(r.report.received_at for r in self.reports)

    @property
    def latest_report_at(self) -> datetime:
        return max(r.report.received_at for r in self.reports)


@dataclass(frozen=True)
class IngestResult:
    status: Literal["new", "linked"]
    report_id: str
    incident_id: str
    incident_version: int
    report_count: int
    category: Category
    colour: str
    priority: Literal["urgent_review", "review"]
    possible_duplicate_of: str | None
    location_confirmed: bool
    extraction_source: Literal["model", "fallback"]
    reason: str
