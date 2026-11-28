from datetime import timedelta

from codex_hack.incidents.briefing import MAX_CHARS

from .conftest import T0, make_report
from .test_store import points_store

TWO_MIN = T0 + timedelta(minutes=2)


def _demo(store, demo_calls, n=2):
    for c in demo_calls[:n]:
        store.ingest(c)
    return "INC-001"


def test_demo_operator_briefing(store, demo_calls):
    snap = store.briefing(_demo(store, demo_calls), TWO_MIN)
    text = snap["text"]
    assert snap["version"] == 2
    for part in [
        "Two callers report three people trapped at Demo Building A near Wat Arun.",
        "Caller one reports an elderly person",
        "Caller two reports blocked road access.",
        "First report two minutes ago.",
        "not verified on site",
        "Recommend a water-rescue unit.",
        "Incident INC-001 is on your dashboard.",
    ]:
        assert part in text, part
    assert "six" not in text  # never summed


def test_briefing_names_no_unit_and_no_eta(store, demo_calls):
    text = store.briefing(_demo(store, demo_calls), TWO_MIN)["text"].lower()
    assert "water rescue 01" not in text and "eta" not in text and "on their way" not in text


def test_single_caller_briefing(store, demo_calls):
    text = store.briefing(_demo(store, demo_calls, n=1), T0 + timedelta(seconds=30))["text"]
    assert text.startswith("One caller reports three people trapped")
    assert "The caller reports an elderly person" in text
    assert "less than a minute ago" in text


def test_unknown_people_are_said_to_be_unknown():
    s = points_store({"x": (13.70, 100.50, "landmark")})
    r = s.ingest(make_report("1", "x", what="The road is flooded", people="I don't know"))
    text = s.briefing(r.incident_id, TWO_MIN)["text"]
    assert "did not say whether anyone is trapped" in text
    assert "approximate, near a landmark" in text


def test_conflict_is_spoken():
    s = points_store({"x": (13.70, 100.50, "exact_address")})
    s.ingest(make_report("1", "x", people="Three people are trapped"))
    r = s.ingest(make_report("2", "x", minutes=1, people="Five people are trapped"))
    text = s.briefing(r.incident_id, TWO_MIN)["text"]
    assert "disagree on how many: three and five" in text


def test_possible_duplicate_is_spoken():
    s = points_store({"a": (13.7439, 100.4885, "landmark"), "b": (13.7441, 100.4886, "landmark")})
    s.ingest(make_report("1", "a"))
    r = s.ingest(make_report("2", "b", minutes=1))
    assert "may be the same incident as INC-001" in s.briefing(r.incident_id, TWO_MIN)["text"]


def test_snapshot_is_stable_and_versioned(store, demo_calls):
    store.ingest(demo_calls[0])
    v1 = store.briefing("INC-001", TWO_MIN)
    assert v1 == store.briefing("INC-001", TWO_MIN)
    store.ingest(demo_calls[1])
    v2 = store.briefing("INC-001", TWO_MIN)
    assert (v1["version"], v2["version"]) == (1, 2)
    assert "blocked road access" not in v1["text"] and "blocked road access" in v2["text"]


def test_many_callers_stay_short():
    s = points_store({"x": (13.70, 100.50, "exact_address")})
    for i in range(15):
        s.ingest(make_report(f"c{i}", "x", minutes=i, what="Water is waist-deep and the road is blocked",
                             people="Two people are trapped with a baby and a person in a wheelchair, one person is injured"))
    [inc] = s.list_incidents(T0 + timedelta(minutes=20))
    text = inc["briefing"]["text"]
    assert len(text) <= MAX_CHARS
    assert "Fifteen callers report two people trapped" in text
    assert "Recommend a water-rescue unit." in text


def test_public_api_round_trip(demo_calls):
    from codex_hack import incidents

    incidents.reset()
    try:
        results = [incidents.ingest(c) for c in demo_calls[:2]]
        assert [r.status for r in results] == ["new", "linked"]
        assert incidents.briefing("INC-001", TWO_MIN)["version"] == 2
    finally:
        incidents.reset()
