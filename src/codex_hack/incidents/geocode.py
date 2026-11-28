"""Turn a spoken Thai location into coordinates.

Local gazetteer first (fixtures/bangkok_places.json, works offline), then
OpenStreetMap Nominatim limited to Bangkok. If both fail, the location is
unconfirmed and the report is still accepted.
"""

from __future__ import annotations

import json
import math
import urllib.parse
import urllib.request
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .models import Location

PLACES_PATH = Path(__file__).resolve().parents[3] / "fixtures" / "bangkok_places.json"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
NOMINATIM_TIMEOUT_S = 1.5
USER_AGENT = "codex-hack-demo/0.1"
# Greater Bangkok, as left,top,right,bottom for Nominatim's viewbox.
BANGKOK_VIEWBOX = "100.30,13.96,100.95,13.49"


@dataclass(frozen=True)
class Place:
    id: str
    name_th: str
    lat: float
    lon: float
    aliases: tuple[str, ...]


@lru_cache(maxsize=4)
def load_places(path: Path = PLACES_PATH) -> tuple[Place, ...]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return tuple(
        Place(
            id=p["id"],
            name_th=p["name_th"],
            lat=float(p["lat"]),
            lon=float(p["lon"]),
            aliases=tuple(a.lower() for a in p["aliases"]),
        )
        for p in data["places"]
    )


def lookup_gazetteer(text: str, places: tuple[Place, ...] | None = None) -> Location | None:
    """The place whose longest alias appears in the text."""
    text = text.lower()
    best: tuple[int, Place] | None = None
    for place in places if places is not None else load_places():
        for alias in place.aliases:
            if alias in text and (best is None or len(alias) > best[0]):
                best = (len(alias), place)
    if best is None:
        return None
    place = best[1]
    return Location(lat=place.lat, lon=place.lon, place_name=place.name_th, source="gazetteer")


def lookup_nominatim(text: str, timeout: float = NOMINATIM_TIMEOUT_S) -> Location | None:
    query = urllib.parse.urlencode(
        {
            "q": text,
            "format": "json",
            "limit": 1,
            "countrycodes": "th",
            "viewbox": BANGKOK_VIEWBOX,
            "bounded": 1,
            "accept-language": "th",
        }
    )
    request = urllib.request.Request(f"{NOMINATIM_URL}?{query}", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            results = json.loads(response.read().decode("utf-8"))
    except Exception:
        return None
    if not results:
        return None
    first = results[0]
    name = (first.get("display_name") or "").split(",")[0].strip() or None
    return Location(lat=float(first["lat"]), lon=float(first["lon"]), place_name=name, source="nominatim")


def locate(text: str, use_network: bool = True) -> Location:
    found = lookup_gazetteer(text)
    if found is None and use_network:
        found = lookup_nominatim(text)
    return found or Location(lat=None, lon=None, place_name=None, source="none")


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in metres (haversine)."""
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))
