import pytest
from shapely.geometry import box, mapping

from codex_hack.flood_area import summarize_flood


def feature(x0, x1, district_id=None):
    return {
        "type": "Feature",
        "geometry": mapping(box(x0, 7, x1, 7.01)),
        "properties": {"name": district_id, "id": district_id} if district_id else {},
    }


def test_area_dissolves_flood_overlap_and_allocates_shared_district_area_once():
    result = summarize_flood(
        [feature(100, 100.02), feature(100.01, 100.04)],
        [feature(100.015, 100.03, "B"), feature(100, 100.025, "A"), feature(100.05, 100.06, "C")],
    )
    summary = result["summary"]
    areas = {item["id"]: item["areaM2"] for item in summary["districts"]}
    total = summary["totalM2"]
    assert areas["A"] == pytest.approx(total * 0.625)
    assert areas["B"] == pytest.approx(total * 0.125)
    assert areas["C"] == 0
    assert summary["unassignedM2"] == pytest.approx(total * 0.25)
    assert sum(areas.values()) + summary["unassignedM2"] == pytest.approx(total)
    assert {item["properties"]["districtId"] for item in result["geojson"]["features"]} == {"A", "B", None}


def test_empty_observation_has_no_overlay_and_returns_zero_area():
    result = summarize_flood([], [feature(100, 100.01, "A")])
    assert result["summary"]["totalM2"] == 0
    assert result["summary"]["districts"][0]["areaM2"] == 0
    assert result["geojson"]["features"] == []
