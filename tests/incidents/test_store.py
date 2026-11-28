from codex_hack.incidents.classify import classify_keywords
from codex_hack.incidents.models import Location
from codex_hack.incidents.store import IncidentStore

from .conftest import make_report

FIRE = "ไฟไหม้ ควันเยอะมาก"
GAS = "ได้กลิ่นแก๊สแรงมาก"


def store_with_points(points: dict[str, tuple[float, float] | None]) -> IncidentStore:
    """A store whose locator maps a location string straight to coordinates."""

    def locator(text: str) -> Location:
        point = points.get(text)
        if point is None:
            return Location(None, None, None, "none")
        return Location(point[0], point[1], text, "gazetteer")

    return IncidentStore(classifier=classify_keywords, locator=locator)


def test_two_callers_one_fire(store, demo_calls):
    first = store.ingest(demo_calls[0])
    second = store.ingest(demo_calls[1])
    assert first.status == "new"
    assert second.status == "joined"
    assert second.incident_id == first.incident_id
    assert second.caller_count == 2


def test_different_category_nearby_opens_new_incident():
    # ~100 m apart
    s = store_with_points({"a": (13.7200, 100.5600), "b": (13.7209, 100.5600)})
    s.ingest(make_report("1", FIRE, "a"))
    result = s.ingest(make_report("2", GAS, "b", minutes=1))
    assert result.status == "new"
    assert result.category == "hazard"


def test_same_category_far_away_opens_new_incident(store):
    store.ingest(make_report("1", FIRE, "ตลาดคลองเตย"))
    result = store.ingest(make_report("2", FIRE, "ตลาดนัดจตุจักร", minutes=2))
    assert result.status == "new"


def test_too_late_to_merge():
    # ~200 m apart, 45 minutes later
    s = store_with_points({"a": (13.7200, 100.5600), "b": (13.7218, 100.5600)})
    s.ingest(make_report("1", FIRE, "a"))
    assert s.ingest(make_report("2", FIRE, "b", minutes=45)).status == "new"


def test_window_counts_from_latest_report():
    s = store_with_points({"a": (13.7200, 100.5600)})
    s.ingest(make_report("1", FIRE, "a"))
    s.ingest(make_report("2", FIRE, "a", minutes=25))
    assert s.ingest(make_report("3", FIRE, "a", minutes=50)).status == "joined"


def test_nearest_incident_wins():
    s = store_with_points({
        "west": (13.7200, 100.5560),
        "east": (13.7200, 100.5640),
        "middle-east": (13.7200, 100.5615),
    })
    s.ingest(make_report("1", FIRE, "west"))
    east = s.ingest(make_report("2", FIRE, "east", minutes=1))
    result = s.ingest(make_report("3", FIRE, "middle-east", minutes=2))
    assert result.status == "joined"
    assert result.incident_id == east.incident_id


def test_report_without_coordinates_always_opens_new_incident():
    s = store_with_points({"a": (13.7200, 100.5600)})
    s.ingest(make_report("1", FIRE, "a"))
    first = s.ingest(make_report("2", FIRE, "somewhere", minutes=1))
    second = s.ingest(make_report("3", FIRE, "somewhere", minutes=2))
    assert (first.status, second.status) == ("new", "new")
    assert not first.location_confirmed
    assert s.list_incidents()[0]["location_unconfirmed"] is True


def test_second_caller_raises_severity(store, demo_calls):
    store.ingest(demo_calls[0])
    [only] = store.list_incidents()
    assert only["severity"] == "medium"
    assert only["trapped"] is None

    store.ingest(demo_calls[1])
    [fire] = store.list_incidents()
    assert fire["trapped"] == 1
    assert fire["severity"] == "high"


def test_no_numbers_given_stays_unknown(store):
    store.ingest(make_report("1", FIRE, "ตลาดคลองเตย", people="ไม่แน่ใจครับ"))
    store.ingest(make_report("2", FIRE, "แยกคลองเตย", minutes=1, people="ไม่รู้ค่ะ"))
    [incident] = store.list_incidents()
    assert (incident["trapped"], incident["injured"], incident["severity"]) == (None, None, "medium")


def test_demo_calls_on_the_dashboard(store, demo_calls):
    statuses = [store.ingest(c).status for c in demo_calls]
    assert statuses == ["new", "joined", "new"]

    incidents = store.list_incidents()
    assert len(incidents) == 2
    gas, fire = incidents  # newest first

    assert fire["category"] == "fire" and fire["colour"] == "red"
    assert fire["caller_count"] == 2 and fire["severity"] == "high"
    assert fire["place_name"] == "ตลาดคลองเตย"
    assert [c["name"] for c in fire["callers"]] == ["สมชาย", "มาลี"]
    assert fire["callers"][1]["location"] == "แยกคลองเตยค่ะ ถนนพระรามสี่"

    assert gas["category"] == "hazard" and gas["colour"] == "yellow"
    assert gas["caller_count"] == 1 and gas["severity"] == "medium"
    assert (gas["trapped"], gas["injured"]) == (0, 0)


def test_incident_list_is_json_serialisable(store, demo_calls):
    import json

    for c in demo_calls:
        store.ingest(c)
    json.dumps(store.list_incidents(), ensure_ascii=False)
