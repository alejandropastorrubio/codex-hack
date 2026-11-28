"""Allocate the mapped flood area to non-overlapping district summaries."""

from pyproj import Transformer
from shapely import make_valid, orient_polygons, union_all
from shapely.geometry import mapping, shape
from shapely.ops import transform

PROJECT_AREA = Transformer.from_crs(4326, 6933, always_xy=True).transform


def _polygons(geometry):
    if geometry.geom_type == "Polygon" and not geometry.is_empty:
        yield geometry
    elif geometry.geom_type in {"MultiPolygon", "GeometryCollection"}:
        for part in geometry.geoms:
            yield from _polygons(part)


def _area(geometry):
    return transform(PROJECT_AREA, geometry).area if not geometry.is_empty else 0.0


def summarize_flood(observed_features, districts):
    """Return totals in square metres and display features assigned to district IDs."""
    flood = union_all([
        part for feature in observed_features for part in _polygons(make_valid(shape(feature["geometry"])))
    ])
    remaining = flood
    summaries = []
    display = []

    def add_display(geometry, district_id):
        display.extend({
            "type": "Feature",
            "properties": {"districtId": district_id},
            "geometry": mapping(orient_polygons(part)),
        } for part in _polygons(geometry))

    # A shared sliver belongs to the first boundary ID, so it appears in one total and one layer.
    for district in sorted(districts, key=lambda item: item["properties"]["id"]):
        properties = district["properties"]
        boundary = shape(district["geometry"])
        intersection = remaining.intersection(boundary)
        area = _area(intersection)
        if area > 0:
            remaining = remaining.difference(boundary)
            add_display(intersection, properties["id"])
        summaries.append({"id": properties["id"], "name": properties["name"], "areaM2": area})

    unassigned = _area(remaining)
    add_display(remaining, None)
    return {
        "summary": {
            "totalM2": _area(flood),
            "unassignedM2": unassigned,
            "districts": sorted(summaries, key=lambda item: (-item["areaM2"], item["name"])),
            "method": "Flood polygons dissolved, allocated to district boundaries, and measured in EPSG:6933.",
        },
        "geojson": {"type": "FeatureCollection", "features": display},
    }
