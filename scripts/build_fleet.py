"""Build web/command/fleet.json: police and fire stations around Asok, and street routes for the simulated fleet.

Stations are real OpenStreetMap features (amenity=police, amenity=fire_station; ODbL, © OpenStreetMap
contributors) from the Overpass API. Routes follow real streets from the public OSRM demo router. The
vehicles that drive them on the dashboard are simulated: they are not real units or real positions.

    uv run python scripts/build_fleet.py               # stations, patrol loops and dispatch routes
    uv run python scripts/build_fleet.py --routes-only  # keep the stations and loops, rebuild the dispatch routes

Dispatch routes are prebuilt for every agency that accepts with an estimate in web/command/scenario.json, from the
station the dashboard picks (fleet.js: the responder's own station, else the nearest one) to the caller's point, so the
simulated data needs no router at run time. Live incidents elsewhere are routed by the browser.
"""

from __future__ import annotations

import json
import math
import random
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "command" / "fleet.json"
SCENARIO = ROOT / "web" / "command" / "scenario.json"
AGENT = "naga-hackathon-dashboard/0.1"
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter", "https://overpass.private.coffee/api/interpreter"]
OSRM = "https://router.project-osrm.org/route/v1/driving/"

ASOK = (13.7372, 100.5603)  # lat, lng of the demo incident (Asok junction)
BBOX = (13.700, 100.520, 13.775, 100.610)  # south, west, north, east for stations
PATROL = (13.718, 100.538, 13.760, 100.592)  # area the simulated cars patrol
POLICE_CARS, FIRE_TRUCKS = 9, 5


def get(url: str, data: bytes | None = None) -> dict:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=60) as res:
        return json.load(res)


def km(a, b) -> float:
    dlat = math.radians(b[0] - a[0])
    dlng = math.radians(b[1] - a[1])
    h = math.sin(dlat / 2) ** 2 + math.cos(math.radians(a[0])) * math.cos(math.radians(b[0])) * math.sin(dlng / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def stations() -> tuple[list[dict], list[dict]]:
    s, w, n, e = BBOX
    query = f'[out:json][timeout:60];(nwr["amenity"~"police|fire_station"]({s},{w},{n},{e}););out center tags;'
    data, last = None, None
    for mirror in OVERPASS:  # the public Overpass servers are often busy; try the next one
        try:
            data = get(mirror, urllib.parse.urlencode({"data": query}).encode()) if "--offline" not in sys.argv else None
            if data is None:
                break
            break
        except Exception as exc:
            last = exc
    if data is None and len(sys.argv) > 1:
        # Offline fallback: a saved Overpass response for the same query (pass its path as the first argument).
        data = json.loads(Path(sys.argv[1]).read_text())
    if data is None:
        raise RuntimeError(f"Overpass unavailable: {last}")
    police, fire = [], []
    for el in data["elements"]:
        tags = el.get("tags", {})
        lat = el.get("lat") or el["center"]["lat"]
        lng = el.get("lon") or el["center"]["lon"]
        th, en = tags.get("name", ""), tags.get("name:en", "")
        if tags.get("amenity") == "police":
            # Metropolitan police stations only, not traffic boxes or posts.
            if "สถานีตำรวจนครบาล" not in th:
                continue
            police.append({"name": en or th, "nameTh": th, "lat": round(lat, 5), "lng": round(lng, 5)})
        elif "สถานีดับเพลิง" in th or "Fire" in en:
            fire.append({"name": en or th, "nameTh": th, "lat": round(lat, 5), "lng": round(lng, 5)})
    for group in (police, fire):
        seen = set()
        group[:] = [x for x in sorted(group, key=lambda x: km(ASOK, (x["lat"], x["lng"]))) if not (x["nameTh"] in seen or seen.add(x["nameTh"]))]
    return police, fire


def route(points: list[tuple[float, float]]) -> list[list[float]]:
    coords = ";".join(f"{lng:.5f},{lat:.5f}" for lat, lng in points)
    data = get(f"{OSRM}{coords}?overview=full&geometries=geojson")
    time.sleep(1.1)  # the public demo router allows about one request per second
    return [[round(x, 5), round(y, 5)] for x, y in data["routes"][0]["geometry"]["coordinates"]]


def loop(rng: random.Random, start: tuple[float, float] | None = None) -> list[list[float]]:
    s, w, n, e = PATROL
    pts = [start or (rng.uniform(s, n), rng.uniform(w, e))]
    pts += [(rng.uniform(s, n), rng.uniform(w, e)) for _ in range(3)]
    return route(pts + [pts[0]])


def scenario_trips(police: list[dict], fire: list[dict]) -> list[tuple[dict, tuple[float, float]]]:
    """(station, caller point) for each accepted line with an estimate on the desk, as fleet.js picks them."""
    scenario = json.loads(SCENARIO.read_text())
    duty = {r["agency"]: r["name"] for r in scenario.get("on_duty", [])}
    calls = sorted((c for c in scenario["calls"] if c.get("focus") and c.get("live")), key=lambda c: c["at"])
    first_call = {}
    for c in calls:
        first_call.setdefault(c["incident"], c["at"])

    def point(incident: str, at: float) -> tuple[float, float]:
        mine = [c for c in calls if c["incident"] == incident]
        c = ([c for c in mine if c["at"] <= at] or mine)[-1]
        return c["place"]["lat"], c["place"]["lng"]

    def nearest(stations: list[dict], pt) -> dict:
        return min(stations, key=lambda s: km(pt, (s["lat"], s["lng"])))

    # Final state of every desk incident's agency lines, oldest incident first (fleet.js: deskIncidents).
    lines: dict[tuple[str, str], dict] = {}
    for u in sorted(scenario["updates"], key=lambda u: u["at"]):
        if u["incident"] not in first_call:
            continue
        line = lines.setdefault((u["incident"], u["agency"]), {})
        line.update({k: v for k, v in u.items() if k in ("status", "name", "eta")})
        if u.get("status") == "accepted":
            line["accepted_at"] = u["at"]
    homes: dict[tuple[str, str], dict] = {}
    trips = []
    for (incident, agency), line in sorted(lines.items(), key=lambda kv: first_call[kv[0][0]]):
        kind_stations = police if agency == "police" else fire
        who = line.get("name") or duty.get(agency)
        accepted = line.get("status") == "accepted" and line.get("eta") is not None
        pt = point(incident, line["accepted_at"] if accepted else float("inf"))
        home = homes.setdefault((agency, who), nearest(kind_stations, pt))
        if accepted:
            trips.append((home, pt))
    return trips


def dispatch_routes(police: list[dict], fire: list[dict]) -> list[dict]:
    routes = []
    for station, pt in scenario_trips(police, fire):
        coords = route([(station["lat"], station["lng"]), pt])
        # start and end are the requested points (station, caller), which the router snaps onto the street.
        routes.append({"from": station["name"], "start": [station["lng"], station["lat"]], "end": [pt[1], pt[0]], "coords": coords})
        print(f"route {station['name']} -> {pt}: {len(coords)} points")
    return routes


def main() -> int:
    if "--routes-only" in sys.argv:
        fleet = json.loads(OUT.read_text())
        try:
            fleet["dispatch_routes"] = dispatch_routes(fleet["police_stations"], fleet["fire_stations"])
        except Exception as exc:
            print(f"Could not build the routes: {exc}", file=sys.stderr)
            return 1
        OUT.write_text(json.dumps(fleet, ensure_ascii=False, separators=(",", ":")))
        print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB), {len(fleet['dispatch_routes'])} dispatch routes")
        return 0
    rng = random.Random(281126)
    try:
        police, fire = stations()
        print(f"{len(police)} police stations, {len(fire)} fire stations; nearest: {police[0]['name']}, {fire[0]['name']}")
        police_loops = [loop(rng) for _ in range(POLICE_CARS)]
        fire_loops = [loop(rng, (f["lat"], f["lng"])) for f in (fire * 3)[:FIRE_TRUCKS]]
        routes = dispatch_routes(police, fire)
    except Exception as exc:  # network or service error: keep the previous file
        print(f"Could not build the fleet: {exc}", file=sys.stderr)
        return 1
    fleet = {
        "note": "Stations: OpenStreetMap (ODbL). Routes: OSRM on OpenStreetMap streets. Vehicles are simulated.",
        "incident": {"lat": ASOK[0], "lng": ASOK[1]},
        "police_stations": police,
        "fire_stations": fire,
        "police_loops": police_loops,
        "fire_loops": fire_loops,
        "dispatch_routes": routes,
    }
    OUT.write_text(json.dumps(fleet, ensure_ascii=False, separators=(",", ":")))
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB), {len(routes)} dispatch routes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
