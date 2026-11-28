import json
import threading
import time

from codex_hack.incidents.classify import extract_keywords
from codex_hack.incidents.models import Location
from codex_hack.incidents.store import IncidentStore

from .conftest import make_report


def points_store(points):
    """A store whose locator maps a location string straight to a place."""

    def locator(text):
        p = points.get(text)
        if p is None:
            return Location(None, None, None, None, "unknown")
        lat, lon, precision = p
        return Location(lat, lon, text, text, precision)

    return IncidentStore(extractor=extract_keywords, locator=locator)


# --- the demo -------------------------------------------------------------------

def test_demo_two_callers_one_incident(store, demo_calls):
    a = store.ingest(demo_calls[0])
    b = store.ingest(demo_calls[1])
    assert (a.status, b.status) == ("new", "linked")
    assert b.incident_id == a.incident_id
    assert b.report_count == 2 and b.incident_version == 2
    assert "same building" in b.reason
    assert a.priority == "urgent_review"  # alert on the first report, do not wait for the second


def test_demo_counts_are_not_summed(store, demo_calls):
    store.ingest(demo_calls[0])
    store.ingest(demo_calls[1])
    [inc] = store.list_incidents()
    trapped = inc["facts"]["trapped"]
    assert (trapped["value"], trapped["conflict"]) == (3, False)
    assert [r["value"] for r in trapped["reports"]] == [3, 3]


def test_demo_access_is_attributed_to_caller_b(store, demo_calls):
    store.ingest(demo_calls[0])
    b = store.ingest(demo_calls[1])
    [inc] = store.list_incidents()
    access = inc["facts"]["access"]
    assert access["value"] == "blocked"
    assert access["reports"] == [{"report_id": b.report_id, "value": "blocked"}]


def test_nearby_different_building_stays_separate(store, demo_calls):
    results = [store.ingest(c) for c in demo_calls]
    assert [r.status for r in results] == ["new", "linked", "new"]
    assert "different building" in results[2].reason
    assert results[2].possible_duplicate_of is None
    assert len(store.list_incidents()) == 2


# --- linking rules ----------------------------------------------------------------

def test_landmark_only_reports_are_flagged_not_merged():
    s = points_store({"near wat arun": (13.7439, 100.4885, "landmark"), "by the temple": (13.7441, 100.4886, "landmark")})
    a = s.ingest(make_report("1", "near wat arun"))
    b = s.ingest(make_report("2", "by the temple", minutes=1))
    assert b.status == "new"
    assert b.possible_duplicate_of == a.incident_id
    assert "possible duplicate" in b.reason


def test_far_away_is_unrelated():
    s = points_store({"x": (13.70, 100.50, "exact_address"), "y": (13.80, 100.60, "exact_address")})
    s.ingest(make_report("1", "x"))
    r = s.ingest(make_report("2", "y", minutes=1))
    assert (r.status, r.possible_duplicate_of) == ("new", None)


def test_same_building_different_hazard_is_not_linked():
    s = points_store({"x": (13.70, 100.50, "exact_address")})
    s.ingest(make_report("1", "x", what="Flooding"))
    r = s.ingest(make_report("2", "x", what="There is a fire", minutes=1))
    assert r.status == "new" and r.category == "fire"


def test_same_building_too_late():
    s = points_store({"x": (13.70, 100.50, "exact_address")})
    s.ingest(make_report("1", "x"))
    assert s.ingest(make_report("2", "x", minutes=61)).status == "new"


def test_window_counts_from_latest_report():
    s = points_store({"x": (13.70, 100.50, "exact_address")})
    s.ingest(make_report("1", "x"))
    s.ingest(make_report("2", "x", minutes=50))
    assert s.ingest(make_report("3", "x", minutes=100)).status == "linked"


def test_unconfirmed_location_never_links():
    s = points_store({})
    a = s.ingest(make_report("1", "somewhere"))
    b = s.ingest(make_report("2", "somewhere", minutes=1))
    assert (a.status, b.status) == ("new", "new")
    assert not a.location_confirmed
    assert s.list_incidents()[0]["location"]["unconfirmed"] is True


def test_repeated_webhook_is_idempotent(store, demo_calls):
    first = store.ingest(demo_calls[0])
    again = store.ingest(demo_calls[0])
    assert again == first
    assert store.list_incidents()[0]["report_count"] == 1


# --- conflicts and unknowns -------------------------------------------------------

def test_conflicting_counts_stay_visible():
    s = points_store({"x": (13.70, 100.50, "exact_address")})
    s.ingest(make_report("1", "x", people="Three people are trapped"))
    s.ingest(make_report("2", "x", people="Five people are trapped", minutes=1))
    [inc] = s.list_incidents()
    t = inc["facts"]["trapped"]
    assert (t["value"], t["conflict"], t["min"], t["max"]) == (None, True, 3, 5)
    assert inc["priority"] == "urgent_review"


def test_unknown_is_not_zero():
    s = points_store({"x": (13.70, 100.50, "exact_address")})
    s.ingest(make_report("1", "x", what="The road is flooded", people="I don't know"))
    [inc] = s.list_incidents()
    assert inc["facts"]["trapped"]["value"] is None
    assert inc["priority"] == "review"


# --- operator merge, privacy, concurrency, JSON -------------------------------------

def test_operator_can_merge_a_possible_duplicate():
    s = points_store({"a": (13.7439, 100.4885, "landmark"), "b": (13.7441, 100.4886, "landmark")})
    a = s.ingest(make_report("1", "a", people="Two people are trapped"))
    b = s.ingest(make_report("2", "b", minutes=1, people="Two people are trapped"))
    merged = s.merge(b.incident_id, a.incident_id)
    assert merged["report_count"] == 2 and merged["version"] == 2
    assert [i["id"] for i in s.list_incidents()] == [a.incident_id]
    assert merged["facts"]["trapped"]["value"] == 2


def test_names_are_private_by_default(store, demo_calls):
    store.ingest(demo_calls[0])
    public = json.dumps(store.list_incidents())
    assert "Somchai" not in public
    assert "Somchai" in json.dumps(store.list_incidents(include_private=True))


def test_concurrent_first_callers_make_one_incident(demo_calls):
    def slow(report):
        time.sleep(0.05)
        return extract_keywords(report)

    s = IncidentStore(extractor=slow)
    results = []
    threads = [threading.Thread(target=lambda c=c: results.append(s.ingest(c))) for c in demo_calls[:2]]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(r.status for r in results) == ["linked", "new"]
    assert len(s.list_incidents()) == 1


def test_incident_json_is_serialisable(store, demo_calls):
    for c in demo_calls:
        store.ingest(c)
    json.dumps(store.list_incidents(), ensure_ascii=False)
