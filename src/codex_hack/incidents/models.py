"""Data types for call reports and incidents."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

Category = Literal["fire", "hazard", "rescue", "other"]
CATEGORIES: tuple[Category, ...] = ("fire", "hazard", "rescue", "other")

COLOURS: dict[str, str] = {
    "fire": "red",
    "hazard": "yellow",
    "rescue": "blue",
    "other": "grey",
}

BANGKOK_TZ = timezone(timedelta(hours=7), "Asia/Bangkok")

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
        value = value.replace(tzinfo=BANGKOK_TZ)
    return value


@dataclass(frozen=True)
class CallReport:
    """One finished intake call, one field per question the agent asked."""

    call_id: str
    received_at: datetime
    caller_name: str
    what: str
    location: str
    people: str = ""
    transcript: str | None = None

    def __post_init__(self) -> None:
        if not (self.call_id or "").strip():
            raise ReportError("call_id")
        if not (self.location or "").strip():
            raise ReportError("location")
        object.__setattr__(self, "received_at", _parse_time(self.received_at))
        object.__setattr__(self, "caller_name", (self.caller_name or "").strip())
        object.__setattr__(self, "what", (self.what or "").strip())
        object.__setattr__(self, "location", self.location.strip())
        object.__setattr__(self, "people", (self.people or "").strip())

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CallReport:
        if data.get("received_at") is None:
            raise ReportError("received_at")
        return cls(
            call_id=data.get("call_id") or "",
            received_at=data["received_at"],
            caller_name=data.get("caller_name") or "",
            what=data.get("what") or "",
            location=data.get("location") or "",
            people=data.get("people") or "",
            transcript=data.get("transcript"),
        )


@dataclass(frozen=True)
class Classification:
    category: Category
    trapped: Count
    injured: Count
    people_detail: str
    source: Literal["model", "fallback"]


@dataclass(frozen=True)
class Location:
    lat: float | None
    lon: float | None
    place_name: str | None
    source: Literal["gazetteer", "nominatim", "none"]

    @property
    def confirmed(self) -> bool:
        return self.lat is not None and self.lon is not None


@dataclass(frozen=True)
class IngestedReport:
    report: CallReport
    classification: Classification
    location: Location


def combine_counts(values: list[Count]) -> Count:
    """Highest number any caller gave, or None if nobody gave a number."""
    numbers = [v for v in values if v is not None]
    return max(numbers) if numbers else None


@dataclass
class Incident:
    id: str
    category: Category
    lat: float | None
    lon: float | None
    place_name: str | None
    location_spoken: str
    reports: list[IngestedReport] = field(default_factory=list)

    @property
    def colour(self) -> str:
        return COLOURS[self.category]

    @property
    def location_unconfirmed(self) -> bool:
        return self.lat is None or self.lon is None

    @property
    def caller_count(self) -> int:
        return len(self.reports)

    @property
    def call_ids(self) -> list[str]:
        return [r.report.call_id for r in self.reports]

    @property
    def first_report_at(self) -> datetime:
        return min(r.report.received_at for r in self.reports)

    @property
    def latest_report_at(self) -> datetime:
        return max(r.report.received_at for r in self.reports)

    @property
    def trapped(self) -> Count:
        return combine_counts([r.classification.trapped for r in self.reports])

    @property
    def injured(self) -> Count:
        return combine_counts([r.classification.injured for r in self.reports])

    @property
    def people_details(self) -> list[str]:
        seen: list[str] = []
        for r in self.reports:
            detail = r.classification.people_detail.strip()
            if detail and detail not in seen:
                seen.append(detail)
        return seen

    @property
    def severity(self) -> Literal["high", "medium"]:
        if (self.trapped or 0) > 0 or (self.injured or 0) > 0:
            return "high"
        return "medium"


@dataclass(frozen=True)
class IngestResult:
    status: Literal["new", "joined"]
    incident_id: str
    caller_count: int
    category: Category
    colour: str
    location_confirmed: bool
    classification_source: Literal["model", "fallback"]
