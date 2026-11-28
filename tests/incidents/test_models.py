from datetime import datetime

import pytest

from codex_hack.incidents.models import CallReport, ReportError


def test_complete_report_is_accepted(store, demo_calls):
    result = store.ingest(demo_calls[0])
    assert result.status == "new"
    assert (result.incident_id, result.report_id) == ("INC-001", "RPT-001")


def test_report_without_location_is_rejected(store, demo_calls):
    with pytest.raises(ReportError) as err:
        store.ingest(dict(demo_calls[0], location="   "))
    assert err.value.field == "location"
    assert store.list_incidents() == []


def test_report_without_call_id_is_rejected():
    with pytest.raises(ReportError) as err:
        CallReport(call_id="", received_at="2026-11-28T15:00:00+00:00", location="Wat Arun")
    assert err.value.field == "call_id"


def test_name_is_optional():
    CallReport(call_id="x", received_at="2026-11-28T15:00:00+00:00", location="Wat Arun", what="flooding")


def test_naive_time_is_the_local_clock():
    naive = datetime.now().replace(microsecond=0)
    report = CallReport(call_id="t", received_at=naive.isoformat(), location="Wat Arun")
    assert report.received_at.tzinfo is not None
    assert report.received_at == naive.astimezone()
