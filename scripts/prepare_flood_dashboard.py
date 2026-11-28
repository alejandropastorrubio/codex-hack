"""Prepare the offline flood dashboard from the two replays and local map inputs."""

import argparse
import gzip
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

import osmium
from shapely import make_valid, orient_polygons
from shapely.geometry import LineString, Point, box, mapping, shape

from codex_hack.flood_area import summarize_flood
from import_hat_yai import LOCAL, MAP_EXTENT, REPLAYS

BOUNDARY_URL = (
    "https://www.geoboundaries.org/data/snapshots/"
    "1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/"
    "gbOpen/THA/ADM2/geoBoundaries-THA-ADM2.geojson"
)
BOUNDARY_SHA = "b7391763af18bd6a9016baf68c688ca32eb62060487b1e0a6fbb8a8884f47e8f"
OSM_URL = "https://download.geofabrik.de/asia/thailand.html"
EXTENT = box(*MAP_EXTENT)
FIXTURES = LOCAL.parent / "fixtures" / "map-context"
ROAD_TYPES = {"motorway", "trunk", "primary", "secondary", "tertiary"}
WATER_TYPES = {"river", "canal"}
PLACE_TYPES = {"city", "town", "suburb", "village"}


def feature(geometry, **properties):
    return {"type": "Feature", "geometry": mapping(geometry), "properties": properties}


def collection(features):
    return {"type": "FeatureCollection", "features": features}


def checksum(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def prepare_districts(path):
    if checksum(path) != BOUNDARY_SHA:
        raise ValueError("The district file does not match the pinned full-resolution boundary snapshot.")
    districts = []
    with path.open(encoding="utf-8") as file:
        for district in json.load(file)["features"]:
            geometry = shape(district["geometry"])
            if not box(*geometry.bounds).intersects(EXTENT):
                continue
            clipped = make_valid(geometry).intersection(EXTENT)
            if clipped.area == 0:
                continue
            properties = district["properties"]
            polygon = clipped.buffer(0)
            districts.append(feature(
                orient_polygons(polygon),
                id=properties["shapeID"],
                name=properties["shapeName"],
            ))
    if not districts:
        raise ValueError("No district boundaries intersect the analysis extent.")
    return districts


def english_name(tags):
    name = tags.get("name:en") or tags.get("name", "")
    return name if name and name.isascii() else ""


class ContextExtract(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.lines = []
        self.places = []

    def node(self, node):
        category = node.tags.get("place")
        if category not in PLACE_TYPES:
            return
        lon, lat = node.location.lon, node.location.lat
        name = english_name(node.tags)
        if name and MAP_EXTENT[0] <= lon <= MAP_EXTENT[2] and MAP_EXTENT[1] <= lat <= MAP_EXTENT[3]:
            self.places.append(feature(Point(lon, lat), kind="place", category=category, name=name))

    def way(self, way):
        road = way.tags.get("highway")
        water = way.tags.get("waterway")
        if road in ROAD_TYPES:
            kind, category = "road", road
        elif water in WATER_TYPES:
            kind, category = "water", water
        else:
            return
        points = [(node.lon, node.lat) for node in way.nodes if node.location.valid()]
        if len(points) < 2:
            return
        min_x, min_y = min(p[0] for p in points), min(p[1] for p in points)
        max_x, max_y = max(p[0] for p in points), max(p[1] for p in points)
        if max_x < MAP_EXTENT[0] or min_x > MAP_EXTENT[2] or max_y < MAP_EXTENT[1] or min_y > MAP_EXTENT[3]:
            return
        line = LineString(points).intersection(EXTENT).simplify(0.000015)
        if line.geom_type in {"LineString", "MultiLineString"} and line.length:
            self.lines.append(feature(line, kind=kind, category=category, name=english_name(way.tags)))


def prepare_context(path):
    with osmium.io.Reader(str(path)) as reader:
        source_date = reader.header().get("osmosis_replication_timestamp")
    extract = ContextExtract()
    extract.apply_file(str(path), locations=True, idx="flex_mem")
    counts = {kind: sum(item["properties"]["kind"] == kind for item in extract.lines) for kind in ("road", "water")}
    if not all(counts.values()) or not extract.places:
        raise ValueError("The OpenStreetMap extract must contain roads, waterways, and English place labels.")
    print(f"Map context: {counts['road']:,} roads, {counts['water']:,} waterways, {len(extract.places):,} places.", flush=True)
    return {
        "source": {
            "name": "OpenStreetMap contributors via Geofabrik",
            "url": OSM_URL,
            "attribution": "© OpenStreetMap contributors",
            "licenseUrl": "https://www.openstreetmap.org/copyright",
            "snapshot": source_date,
            "sha256": checksum(path),
        },
        **collection(extract.lines + extract.places),
    }


def save_json(path, data):
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    path.write_bytes(gzip.compress(payload, compresslevel=5, mtime=0) if path.suffix == ".gz" else payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--districts", type=Path, help="Rebuild the district crop from the pinned Thailand ADM2 GeoJSON.")
    parser.add_argument("--osm", type=Path, help="Rebuild the map context from a Geofabrik Thailand PBF or a local subset.")
    args = parser.parse_args()

    out = LOCAL / "flood-dashboard"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as temporary:
        staging = Path(temporary)
        if args.districts:
            print("Preparing district boundaries…", flush=True)
            districts = prepare_districts(args.districts)
            save_json(staging / "districts.json.gz", {
                "source": {
                    "name": "geoBoundaries Thailand ADM2 (2019)",
                    "url": BOUNDARY_URL,
                    "license": "CC BY 3.0 IGO",
                    "attribution": "geoBoundaries, OCHA and the Royal Thai Survey Department",
                    "sha256": BOUNDARY_SHA,
                },
                **collection(districts),
            })
        else:
            shutil.copyfile(FIXTURES / "districts.json.gz", staging / "districts.json.gz")
            districts = json.loads(gzip.decompress((staging / "districts.json.gz").read_bytes()))["features"]
        catalog = []
        for date, definition in REPLAYS.items():
            replay = json.loads((LOCAL / definition.output_file).read_bytes())
            observation_id = f"hat-yai-{date}"
            if replay["observation"]["date"] != date or replay["provenance"]["sha256"] != definition.sha256:
                raise ValueError(f"Reimport the pinned observation for {date}.")
            entry = {
                "id": observation_id,
                **{key: replay[key] for key in ("mode", "observation", "coverageLabel", "source")},
                "productScope": replay["provenance"]["productScope"],
                "analysisExtent": MAP_EXTENT,
            }
            result = summarize_flood(replay["geojson"]["features"], districts)
            print(f"{date}: {result['summary']['totalM2'] / 1e6:.3f} km² across the mapped area.", flush=True)
            save_json(staging / f"{observation_id}.json.gz", {
                **entry,
                "provenance": replay["provenance"],
                **result,
            })
            catalog.append(entry)
        if args.osm:
            print("Extracting local roads, waterways, and places…", flush=True)
            save_json(staging / "context.json.gz", prepare_context(args.osm))
        else:
            shutil.copyfile(FIXTURES / "context.json.gz", staging / "context.json.gz")
        save_json(staging / "catalog.json", {"observations": catalog, "defaultId": catalog[0]["id"]})
        for file in staging.iterdir():
            if file.name != "catalog.json":
                file.replace(out / file.name)
        (staging / "catalog.json").replace(out / "catalog.json")
    print("Prepared the offline dashboard in _local/flood-dashboard.")


if __name__ == "__main__":
    main()
