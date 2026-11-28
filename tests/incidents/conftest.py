from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from codex_hack.incidents.classify import classify_keywords
from codex_hack.incidents.geocode import locate
from codex_hack.incidents.models import CallReport
from codex_hack.incidents.store import IncidentStore

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"
T0 = datetime.fromisoformat("2026-11-28T14:02:00+07:00")


def offline_locate(text: str):
    return locate(text, use_network=False)


@pytest.fixture
def store() -> IncidentStore:
    """A store that never touches the network: keyword classifier, gazetteer only."""
    return IncidentStore(classifier=classify_keywords, locator=offline_locate)


@pytest.fixture
def demo_calls() -> list[dict]:
    return json.loads((FIXTURES / "demo_calls.json").read_text(encoding="utf-8"))["calls"]


def make_report(call_id: str, what: str, location: str, minutes: float = 0, people: str = "", name: str = "ผู้แจ้ง") -> CallReport:
    return CallReport(
        call_id=call_id,
        received_at=T0 + timedelta(minutes=minutes),
        caller_name=name,
        what=what,
        location=location,
        people=people,
    )
