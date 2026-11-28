"""Group emergency call reports into incidents and brief fire crews.

Usage from the Twilio side, after the agent's read-back and before its closing line:

    from codex_hack.incidents import ingest
    result = ingest({"call_id": ..., "received_at": ..., "caller_name": ...,
                     "what": ..., "location": ..., "people": ...})
    if result.status == "joined": ...   # say "this has already been reported"

Usage from the dashboard side:

    from codex_hack.incidents import list_incidents
    list_incidents()   # JSON-ready list, newest first, each with its briefing
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .models import COLOURS, CallReport, IngestResult, ReportError
from .store import IncidentStore

_store = IncidentStore()


def default_store() -> IncidentStore:
    return _store


def ingest(report: CallReport | dict[str, Any]) -> IngestResult:
    return _store.ingest(report)


def list_incidents(now: datetime | None = None) -> list[dict[str, Any]]:
    return _store.list_incidents(now)


def briefing(incident_id: str, now: datetime | None = None) -> str:
    return _store.briefing(incident_id, now)


def reset() -> None:
    _store.reset()


__all__ = [
    "COLOURS",
    "CallReport",
    "IncidentStore",
    "IngestResult",
    "ReportError",
    "briefing",
    "default_store",
    "ingest",
    "list_incidents",
    "reset",
]
