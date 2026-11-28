from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from codex_hack.incidents.classify import extract_keywords
from codex_hack.incidents.models import CallReport
from codex_hack.incidents.store import IncidentStore

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"
T0 = datetime.fromisoformat("2026-11-28T15:02:00+00:00")


@pytest.fixture
def store() -> IncidentStore:
    """A store that never touches the network: keyword extraction, gazetteer lookup."""
    return IncidentStore(extractor=extract_keywords)


@pytest.fixture
def demo_calls() -> list[dict]:
    return json.loads((FIXTURES / "demo_calls.json").read_text(encoding="utf-8"))["calls"]


def make_report(call_id: str, location: str, what: str = "The street is flooded.", minutes: float = 0,
                people: str = "") -> CallReport:
    return CallReport(
        call_id=call_id,
        received_at=T0 + timedelta(minutes=minutes),
        location=location,
        what=what,
        people=people,
    )
