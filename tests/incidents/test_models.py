import pytest

from codex_hack.incidents.models import CallReport, ReportError, combine_counts


def test_complete_report_is_accepted(store, demo_calls):
    result = store.ingest(demo_calls[0])
    assert result.status == "new"
    assert result.incident_id == "INC-001"


def test_report_without_location_is_rejected(store, demo_calls):
    bad = dict(demo_calls[0], location="   ")
    with pytest.raises(ReportError) as err:
        store.ingest(bad)
    assert err.value.field == "location"
    assert "location" in str(err.value)
    assert store.list_incidents() == []


def test_report_without_call_id_is_rejected():
    with pytest.raises(ReportError) as err:
        CallReport(call_id="", received_at="2026-11-28T14:00:00+07:00", caller_name="x", what="ไฟไหม้", location="สนามหลวง")
    assert err.value.field == "call_id"


def test_naive_time_is_read_as_bangkok():
    report = CallReport(call_id="a", received_at="2026-11-28T14:00:00", caller_name="x", what="ไฟไหม้", location="สนามหลวง")
    assert report.received_at.utcoffset().total_seconds() == 7 * 3600


def test_combine_counts_keeps_unknown():
    assert combine_counts([None, None]) is None
    assert combine_counts([None, 1, 0]) == 1
    assert combine_counts([0, 0]) == 0
