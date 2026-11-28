import io
import json

from codex_hack.incidents import geocode
from codex_hack.incidents.geocode import distance_m, load_places, locate, lookup_gazetteer


def _place(place_id):
    return next(p for p in load_places() if p.id == place_id)


def test_demo_locations_resolve_offline(demo_calls):
    names = [locate(c["location"], use_network=False).place_name for c in demo_calls]
    assert names == ["ตลาดคลองเตย", "แยกคลองเตย", "ตลาดนัดจตุจักร"]


def test_known_landmark_is_near_khlong_toei_intersection():
    loc = locate("แยกคลองเตย ถนนพระรามสี่", use_network=False)
    target = _place("khlong-toei-intersection")
    assert loc.source == "gazetteer"
    assert distance_m(loc.lat, loc.lon, target.lat, target.lon) <= 300


def test_demo_fire_landmarks_are_within_merge_radius():
    a, b = _place("khlong-toei-market"), _place("khlong-toei-intersection")
    assert distance_m(a.lat, a.lon, b.lat, b.lon) <= 500


def test_longest_alias_wins():
    # "ตลาดนัดจตุจักร" is longer than "ตลาดจตุจักร"; both point to the market,
    # and the road name in the text must not matter.
    assert lookup_gazetteer("ตลาดนัดจตุจักร ใกล้ประตูหนึ่งครับ").place_name == "ตลาดนัดจตุจักร"


def test_unknown_place_offline():
    loc = locate("หลังบ้านป้าแดง", use_network=False)
    assert not loc.confirmed
    assert loc.source == "none"


def test_falls_back_to_nominatim(monkeypatch):
    body = json.dumps([{"lat": "13.73", "lon": "100.52", "display_name": "ถนนสีลม, แขวงสีลม"}]).encode()

    class FakeResponse(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(geocode.urllib.request, "urlopen", lambda req, timeout: FakeResponse(body))
    loc = locate("ถนนสีลม ซอยห้า")
    assert loc.source == "nominatim"
    assert (loc.lat, loc.lon, loc.place_name) == (13.73, 100.52, "ถนนสีลม")


def test_nominatim_failure_means_unconfirmed(monkeypatch):
    def boom(req, timeout):
        raise OSError("no wifi")

    monkeypatch.setattr(geocode.urllib.request, "urlopen", boom)
    assert not locate("ที่ไหนสักแห่ง").confirmed
