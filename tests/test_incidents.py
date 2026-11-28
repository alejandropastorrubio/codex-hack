"""Tests for add-officer-dispatch task 2.1: the in-memory incident store."""

import itertools
import json
import threading

import pytest

from codex_hack.incidents import Conflict, IncidentError, IncidentStore, NotFound

ASOK_1 = dict(
    incident_type="flood",
    location="Asok junction, Sukhumvit Road",
    summary="Road flooded knee-high, cars stalling.",
    injuries="Nobody hurt.",
    callback_number="0812345678",
)
ASOK_2 = dict(
    incident_type="flood",
    location="Asok, near the BTS",
    summary="Water rising fast; an elderly woman is stuck in her car.",
    injuries="Elderly woman trapped in her car, not known to be hurt.",
    callback_number="0898765432",
)


@pytest.fixture
def events():
    return []


@pytest.fixture
def store(events):
    ticks = itertools.count()
    return IncidentStore(publish=events.append, clock=lambda: f"2026-11-28T15:00:{next(ticks):02d}Z")


def new_incident(store):
    status, inc = store.report("rtc_caller1", **ASOK_1)
    assert status == "new"
    return inc["id"]


# --- the four checks named in task 2.1 ---------------------------------------------

def test_linked_report_merges_details_and_adds_no_assignment(store):
    incident_id = new_incident(store)
    store.add_assignment(incident_id, "police", "ringing")

    status, inc = store.report("rtc_caller2", same_incident_id=incident_id, **ASOK_2)

    assert status == "linked"
    assert len(inc["reports"]) == 2
    assert inc["summary"] == ASOK_2["summary"]          # newest summary wins (design decision 4)
    assert inc["injuries"] == ASOK_2["injuries"]
    assert inc["location"] == ASOK_1["location"]        # location kept on a link
    assert [a["agency"] for a in inc["assignments"]] == ["police"]  # nothing dispatched again
    # Nothing a caller said is lost: each report keeps its own details (context §5).
    assert inc["reports"][0]["details"]["summary"] == ASOK_1["summary"]
    assert inc["reports"][1]["details"]["location"] == ASOK_2["location"]


def test_claim_succeeds_only_from_ringing(store):
    incident_id = new_incident(store)
    store.add_assignment(incident_id, "police", "ringing")

    inc = store.claim(incident_id, "police", "Somsak")
    police = inc["assignments"][0]
    assert (police["status"], police["responder"]) == ("in_briefing", "Somsak")

    with pytest.raises(Conflict):
        store.claim(incident_id, "police", "Second phone")  # second answer -> 409


def test_claim_refused_for_no_unit_and_unanswered(store):
    incident_id = new_incident(store)
    store.add_assignment(incident_id, "ambulance", "no_unit")
    store.add_assignment(incident_id, "police", "ringing")
    store.mark_unanswered(incident_id, "police")
    for agency in ("ambulance", "police"):
        with pytest.raises(Conflict):
            store.claim(incident_id, agency, "Somsak")


def test_decision_fields_are_stored(store):
    incident_id = new_incident(store)
    store.add_assignment(incident_id, "police", "ringing")
    store.claim(incident_id, "police", "Somsak")
    store.add_assignment(incident_id, "fire", "ringing",
                         requested_by={"name": "Somsak", "agency": "police", "reason": "Need a rescue boat"})
    store.claim(incident_id, "fire", "Niran")

    inc = store.record_decision(incident_id, "fire", "accept", eta_minutes=5)
    fire = next(a for a in inc["assignments"] if a["agency"] == "fire")
    assert (fire["status"], fire["responder"], fire["eta_minutes"]) == ("accepted", "Niran", 5)
    assert fire["requested_by"] == {"name": "Somsak", "agency": "police", "reason": "Need a rescue boat"}

    inc = store.record_decision(incident_id, "police", "decline", reason="Handing over to fire and rescue")
    police = next(a for a in inc["assignments"] if a["agency"] == "police")
    assert (police["status"], police["reason"], police["eta_minutes"]) == ("declined", "Handing over to fire and rescue", None)


def test_snapshot_round_trips_as_json(store):
    incident_id = new_incident(store)
    store.add_assignment(incident_id, "police", "ringing")
    store.append_line("rtc_caller1", "agent", "Bangkok emergency line, what happened?", "item_1")
    snap = store.snapshot()
    assert json.loads(json.dumps(snap)) == snap
    assert set(snap[0]) == {"id", "type", "location", "summary", "injuries", "callback_numbers",
                            "created_at", "updated_at", "reports", "assignments"}
    assert set(snap[0]["reports"][0]) >= {"call_id", "reported_at", "connected", "transcript"}
    assert set(snap[0]["assignments"][0]) == {"agency", "status", "responder", "eta_minutes", "reason",
                                              "requested_by", "dispatched_at", "transcript"}


# --- reports ---------------------------------------------------------------------

def test_ids_and_times_follow_the_contract(store):
    _, inc = store.report("rtc_caller1", **ASOK_1)
    assert inc["id"] == "INC-1"
    assert inc["created_at"].endswith("Z")
    _, other = store.report("rtc_other", incident_type="fire", location="Sukhumvit Soi 11",
                            summary="Fire in a shophouse.", injuries="Unknown.")
    assert other["id"] == "INC-2"


def test_same_call_reporting_again_updates_its_report(store):
    incident_id = new_incident(store)
    status, inc = store.report("rtc_caller1", **dict(ASOK_1, summary="Road flooded knee-high, now waist-high."))
    assert status == "updated"
    assert inc["id"] == incident_id
    assert len(inc["reports"]) == 1
    assert inc["summary"] == "Road flooded knee-high, now waist-high."
    assert len(store.snapshot()) == 1


def test_link_to_unknown_incident_is_refused(store):
    with pytest.raises(NotFound):
        store.report("rtc_caller2", same_incident_id="INC-9", **ASOK_2)
    assert store.snapshot() == []


@pytest.mark.parametrize("bad", [dict(incident_type="tsunami"), dict(location="  ")])
def test_bad_report_is_refused(store, bad):
    with pytest.raises(IncidentError):
        store.report("rtc_x", **dict(ASOK_1, **bad))
    assert store.snapshot() == []


def test_callback_numbers_are_private_by_default(store):
    incident_id = new_incident(store)
    store.report("rtc_caller2", same_incident_id=incident_id, **ASOK_2)
    public = json.dumps(store.snapshot())
    assert "0812345678" not in public and "0898765432" not in public
    private = store.get(incident_id, include_private=True)
    assert private["callback_numbers"] == ["0812345678", "0898765432"]


def test_open_incidents_list_for_intake_instructions(store):
    incident_id = new_incident(store)
    store.report("rtc_caller2", same_incident_id=incident_id, **ASOK_2)
    assert store.open_incidents() == [{
        "id": "INC-1", "type": "flood", "location": ASOK_1["location"],
        "summary": ASOK_2["summary"], "reports": 2,
    }]


# --- transcripts and connections ------------------------------------------------------

def test_transcript_lines_go_to_the_right_report_in_order(store):
    incident_id = new_incident(store)
    store.report("rtc_caller2", same_incident_id=incident_id, **ASOK_2)
    store.append_line("rtc_caller1", "agent", "What happened?", "a1")
    store.append_line("rtc_caller2", "agent", "What happened?", "b1")
    store.append_line("rtc_caller1", "caller", "Asok is flooded.", "a2")
    inc = store.get(incident_id)
    assert [l["text"] for l in inc["reports"][0]["transcript"]] == ["What happened?", "Asok is flooded."]
    assert [l["item_id"] for l in inc["reports"][1]["transcript"]] == ["b1"]


def test_same_item_id_updates_the_line(store):
    new_incident(store)
    store.append_line("rtc_caller1", "agent", "What hap", "a1")
    inc = store.append_line("rtc_caller1", "agent", "What happened?", "a1")
    assert [(l["role"], l["text"]) for l in inc["reports"][0]["transcript"]] == [("agent", "What happened?")]


def test_lines_for_a_call_without_a_report_are_ignored(store, events):
    assert store.append_line("rtc_not_reported_yet", "caller", "Hello?", "x1") is None
    assert events == []


def test_briefing_transcript_goes_to_its_assignment(store):
    incident_id = new_incident(store)
    store.add_assignment(incident_id, "police", "ringing")
    store.claim(incident_id, "police", "Somsak")
    store.attach_briefing(incident_id, "police", "rtc_brief_police")
    inc = store.append_line("rtc_brief_police", "responder", "How deep is the water?", "p1")
    assert inc["assignments"][0]["transcript"][0]["text"] == "How deep is the water?"
    assert inc["reports"][0]["transcript"] == []
    assert store.briefing_target("rtc_brief_police") == (incident_id, "police")
    assert "briefing_call_id" not in inc["assignments"][0]


def test_disconnected_callers_are_not_relayed_to(store):
    incident_id = new_incident(store)
    store.report("rtc_caller2", same_incident_id=incident_id, **ASOK_2)
    store.mark_disconnected("rtc_caller1")
    assert store.connected_caller_calls(incident_id) == ["rtc_caller2"]
    assert store.mark_disconnected("rtc_caller1") is None  # already off the line: no event
    assert store.mark_disconnected("rtc_never_reported") is None


# --- assignment state machine ------------------------------------------------------------

def test_one_assignment_per_agency(store):
    incident_id = new_incident(store)
    created, _ = store.add_assignment(incident_id, "fire", "ringing")
    again, inc = store.add_assignment(incident_id, "fire", "ringing",
                                      requested_by={"name": "Somsak", "agency": "police", "reason": "boat"})
    assert (created, again) == (True, False)
    assert len(inc["assignments"]) == 1 and inc["assignments"][0]["requested_by"] is None


def test_timeout_does_not_override_a_claim(store, events):
    incident_id = new_incident(store)
    store.add_assignment(incident_id, "police", "ringing")
    store.claim(incident_id, "police", "Somsak")
    before = len(events)
    assert store.mark_unanswered(incident_id, "police") is None
    assert len(events) == before
    assert store.get(incident_id)["assignments"][0]["status"] == "in_briefing"


def test_failed_briefing_call_rings_again(store):
    incident_id = new_incident(store)
    store.add_assignment(incident_id, "fire", "ringing")
    store.claim(incident_id, "fire", "Niran")
    store.attach_briefing(incident_id, "fire", "rtc_brief_fire")
    inc = store.revert_claim(incident_id, "fire")
    assert (inc["assignments"][0]["status"], inc["assignments"][0]["responder"]) == ("ringing", None)
    assert store.briefing_target("rtc_brief_fire") is None
    store.claim(incident_id, "fire", "Other firefighter")  # can be answered again


def test_accepted_never_goes_back(store):
    incident_id = new_incident(store)
    store.add_assignment(incident_id, "fire", "ringing")
    store.claim(incident_id, "fire", "Niran")
    store.record_decision(incident_id, "fire", "accept", eta_minutes=5)
    for action in (lambda: store.record_decision(incident_id, "fire", "decline", reason="x"),
                   lambda: store.revert_claim(incident_id, "fire"),
                   lambda: store.claim(incident_id, "fire", "Someone")):
        with pytest.raises(Conflict):
            action()
    assert store.mark_unanswered(incident_id, "fire") is None


@pytest.mark.parametrize("eta", [None, 0, -3, 5.5, True, 10_000])
def test_accept_needs_a_real_arrival_time(store, eta):
    incident_id = new_incident(store)
    store.add_assignment(incident_id, "fire", "ringing")
    store.claim(incident_id, "fire", "Niran")
    with pytest.raises(IncidentError):
        store.record_decision(incident_id, "fire", "accept", eta_minutes=eta)
    assert store.get(incident_id)["assignments"][0]["status"] == "in_briefing"


def test_decision_before_answer_is_refused(store):
    incident_id = new_incident(store)
    store.add_assignment(incident_id, "fire", "ringing")
    with pytest.raises(Conflict):
        store.record_decision(incident_id, "fire", "accept", eta_minutes=5)


@pytest.mark.parametrize("call", [
    lambda s: s.claim("INC-1", "coastguard", "x"),
    lambda s: s.claim("INC-1", "ambulance", "x"),
    lambda s: s.claim("INC-7", "police", "x"),
])
def test_unknown_agency_assignment_or_incident(store, call):
    new_incident(store)
    store.add_assignment("INC-1", "police", "ringing")
    with pytest.raises(IncidentError):
        call(store)


# --- publish hook ------------------------------------------------------------------------

def test_every_change_publishes_the_full_incident(store, events):
    incident_id = new_incident(store)
    store.add_assignment(incident_id, "police", "ringing")
    store.claim(incident_id, "police", "Somsak")
    assert [e["type"] for e in events] == ["incident"] * 3
    assert events[-1]["incident"]["assignments"][0]["status"] == "in_briefing"
    assert events[0]["incident"]["assignments"] == []  # each event is a copy, not a live view
    assert "0812345678" not in json.dumps(events)


def test_refused_actions_publish_nothing(store, events):
    incident_id = new_incident(store)
    store.add_assignment(incident_id, "police", "ringing")
    store.claim(incident_id, "police", "Somsak")
    before = len(events)
    with pytest.raises(Conflict):
        store.claim(incident_id, "police", "Again")
    assert len(events) == before


def test_concurrent_claims_have_one_winner(store):
    incident_id = new_incident(store)
    store.add_assignment(incident_id, "fire", "ringing")
    wins, losses = [], []

    def answer(name):
        try:
            store.claim(incident_id, "fire", name)
            wins.append(name)
        except Conflict:
            losses.append(name)

    threads = [threading.Thread(target=answer, args=(f"phone{i}",)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(wins) == 1 and len(losses) == 7


def test_reset(store):
    new_incident(store)
    store.reset()
    assert store.snapshot() == []
    _, inc = store.report("rtc_again", **ASOK_1)
    assert inc["id"] == "INC-1"
