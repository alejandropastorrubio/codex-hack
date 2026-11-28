import pytest

from codex_hack.incidents.geocode import distance_m, load_places, locate


def _place(place_id):
    return next(p for p in load_places() if p.id == place_id)


def test_demo_locations_resolve(demo_calls):
    ids = [locate(c["location"]).place_id for c in demo_calls]
    assert ids == ["demo-building-a", "demo-building-a", "demo-building-b"]


def test_building_beats_landmark_and_is_simulated():
    loc = locate("Demo Building A near Wat Arun")
    assert (loc.place_id, loc.precision, loc.simulated) == ("demo-building-a", "exact_address", True)


def test_landmark_only():
    loc = locate("somewhere near Wat Arun")
    assert (loc.place_id, loc.precision, loc.simulated) == ("wat-arun", "landmark", False)


def test_demo_buildings_are_close_but_distinct():
    a, b = _place("demo-building-a"), _place("demo-building-b")
    d = distance_m(a.lat, a.lon, b.lat, b.lon)
    assert 100 < d < 200


def test_demo_buildings_are_near_wat_arun():
    a, w = _place("demo-building-a"), _place("wat-arun")
    assert distance_m(a.lat, a.lon, w.lat, w.lon) < 250


@pytest.mark.parametrize("text, place_id", [
    ("ตลาด คลองเตย", "khlong-toei-market"),
    ("ใกล้ศูนย์ประชุมสิริกิติ์", "qsncc"),
    ("แถวจตุจักร", "chatuchak-market"),
    ("WAT  ARUN", "wat-arun"),
    ("วัด อรุณ", "wat-arun"),
])
def test_spacing_case_and_short_names(text, place_id):
    assert locate(text).place_id == place_id


def test_latin_aliases_match_whole_words():
    assert locate("the building across the road").place_id is None
    assert locate("building a").place_id == "demo-building-a"


def test_unknown_place_is_unconfirmed():
    loc = locate("behind my aunt's house")
    assert not loc.confirmed and loc.precision == "unknown"


def test_no_network_is_used(monkeypatch):
    import urllib.request

    def boom(*a, **k):
        raise AssertionError("geocoding must not use the network")

    monkeypatch.setattr(urllib.request, "urlopen", boom)
    locate("a place nobody knows")
