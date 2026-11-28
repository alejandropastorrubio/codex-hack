"""FloodLink incident intelligence: link citizen call reports into incidents and brief the operator.

From the voice side, as soon as the key facts are collected:

    from codex_hack.incidents import ingest
    result = ingest({"call_id": call_sid, "received_at": "2026-11-28T15:02:00+00:00",
                     "location": "Demo Building A near Wat Arun",
                     "what": "The water is rising fast.",
                     "people": "Three people are trapped upstairs, including an elderly woman."})
    result.status          # "new" or "linked"
    result.priority        # "urgent_review" -> alert the operator now, do not wait for more calls
    result.reason          # one sentence explaining the linking decision

For the operator call (read when the officer answers, so late callers are included):

    from codex_hack.incidents import briefing
    snapshot = briefing("INC-001")   # {"incident_id", "version", "generated_at", "text"}

For the dashboard:

    from codex_hack.incidents import list_incidents
    list_incidents()   # JSON-ready, newest first; caller names hidden unless include_private=True

This module never places calls, records approvals or dispatches anyone.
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


def list_incidents(now: datetime | None = None, include_private: bool = False) -> list[dict[str, Any]]:
    return _store.list_incidents(now, include_private)


def briefing(incident_id: str, now: datetime | None = None) -> dict[str, Any]:
    return _store.briefing(incident_id, now)


def merge(incident_id: str, into_id: str) -> dict[str, Any]:
    return _store.merge(incident_id, into_id)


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
    "merge",
    "reset",
]
