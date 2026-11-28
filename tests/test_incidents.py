import json

import pytest

from codex_hack.incidents import IncidentStore, NotRinging


def make_store():
    published = []
    return IncidentStore(publish=published.append), published


def flood(store, call_id="rtc_a"):
    return store.create(
        call_id=call_id, type="flood", location="Asok junction, Sukhumvit",
        summary="Road flooded knee-high, cars stalling.", injuries="None", callback_number="0812345678",
    )


def test_create_publishes_and_numbers_incidents():
    store, published = make_store()
    first = flood(store)
    second = flood(store, "rtc_b")
    assert (first.id, second.id) == ("INC-1", "INC-2")
    assert published[-1] is second
    assert first.reports[0].call_id == "rtc_a"


def test_lines_spoken_before_the_report_are_kept():
    store, _ = make_store()
    store.append_line("rtc_a", "agent", "Bangkok emergency line, what is your emergency?", "i1")
    store.append_line("rtc_a", "caller", "", "i2")  # committed, transcription pending
    store.append_line("rtc_a", "agent", "Is anyone hurt?", "i3")
    store.append_line("rtc_a", "caller", "Asok is flooded.", "i2")  # transcription lands late
    incident = flood(store)
    store.append_line("rtc_a", "caller", "Nobody is hurt.", "i4")
    texts = [line.text for line in incident.reports[0].transcript]
    assert texts == [
        "Bangkok emergency line, what is your emergency?", "Asok is flooded.", "Is anyone hurt?", "Nobody is hurt.",
    ]


def test_linked_report_merges_details_and_adds_no_assignment():
    store, _ = make_store()
    incident = flood(store)
    store.add_assignment(incident.id, "police", "ringing")
    store.link_report(
        incident.id, call_id="rtc_b", summary="Water rising, elderly woman stuck in her car.",
        injuries="Elderly woman trapped in car", callback_number="0899999999",
    )
    assert len(incident.reports) == 2
    assert [a.agency for a in incident.assignments] == ["police"]
    assert incident.summary.startswith("Water rising")
    assert incident.location == "Asok junction, Sukhumvit"
    assert incident.callback_numbers == ["0812345678", "0899999999"]


def test_linking_the_same_call_twice_adds_one_report():
    store, _ = make_store()
    incident = flood(store)
    for _ in range(2):
        store.link_report(incident.id, call_id="rtc_b", summary="s", injuries="i")
    assert len(incident.reports) == 2


def test_claim_only_from_ringing():
    store, _ = make_store()
    incident = flood(store)
    store.add_assignment(incident.id, "police", "ringing")
    claimed = store.claim(incident.id, "police", "Somchai")
    assert (claimed.status, claimed.responder) == ("in_briefing", "Somchai")
    with pytest.raises(NotRinging):
        store.claim(incident.id, "police", "Niran")
    with pytest.raises(KeyError):
        store.claim(incident.id, "rescue", "Niran")
    with pytest.raises(KeyError):
        store.claim("INC-99", "police", "Niran")


def test_decision_fields_and_briefing_transcript():
    store, _ = make_store()
    incident = flood(store)
    store.add_assignment(incident.id, "rescue", "ringing", requested_by={"name": "Somchai", "agency": "police", "reason": "boat"})
    store.claim(incident.id, "rescue", "Niran")
    store.register_briefing(incident.id, "rescue", "rtc_brief")
    store.append_line("rtc_brief", "responder", "We'll bring a boat, five minutes.", "b1")
    store.update_assignment(incident.id, "rescue", status="accepted", eta_minutes=5)
    rescue = incident.assignment("rescue")
    assert (rescue.status, rescue.responder, rescue.eta_minutes) == ("accepted", "Niran", 5)
    assert rescue.transcript[0].role == "responder"
    assert incident.reports[0].transcript == []


def test_snapshot_round_trips_as_json_and_hides_pending_lines():
    store, _ = make_store()
    store.append_line("rtc_a", "caller", "", "i1")
    incident = flood(store)
    store.add_assignment(incident.id, "police", "ringing")
    data = json.loads(json.dumps(store.snapshot()))
    assert data[0]["id"] == "INC-1"
    assert data[0]["reports"][0]["transcript"] == []
    assert data[0]["assignments"][0]["status"] == "ringing"
    assert "briefing_call_id" not in data[0]["assignments"][0]


def test_mark_disconnected():
    store, _ = make_store()
    incident = flood(store)
    store.mark_disconnected("rtc_a")
    assert incident.reports[0].connected is False
