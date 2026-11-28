"""Turn a spoken location into coordinates from a curated, verified gazetteer.

Deterministic and offline: fixtures/bangkok_places.json. There is no call to a
public geocoder (FloodLink context §7: do not send agent-driven requests to the
public Nominatim endpoint). A location that matches nothing stays unconfirmed:
no invented pin.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .models import UNKNOWN_LOCATION, Location, Precision

PLACES_PATH = Path(__file__).resolve().parents[3] / "fixtures" / "bangkok_places.json"


@dataclass(frozen=True)
class Place:
    id: str
    name: str
    lat: float
    lon: float
    precision: Precision
    simulated: bool
    aliases: tuple[str, ...]
    patterns: tuple[re.Pattern[str], ...]


def normalise(text: str) -> str:
    """Lowercase and drop all whitespace."""
    return re.sub(r"\s+", "", text.lower())


def alias_pattern(alias: str) -> re.Pattern[str]:
    """Match an alias with any spacing ('ตลาด คลองเตย' = 'ตลาดคลองเตย'), and whole words for Latin script,
    so 'building a' does not match inside 'building across the road'."""
    body = r"\s*".join(re.escape(ch) for ch in normalise(alias))
    left = r"(?<![a-z0-9])" if re.match(r"[a-z0-9]", normalise(alias)) else ""
    right = r"(?![a-z0-9])" if re.search(r"[a-z0-9]$", normalise(alias)) else ""
    return re.compile(left + body + right)


@lru_cache(maxsize=4)
def load_places(path: Path = PLACES_PATH) -> tuple[Place, ...]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return tuple(
        Place(
            id=p["id"],
            name=p["name"],
            lat=float(p["lat"]),
            lon=float(p["lon"]),
            precision=p.get("precision", "landmark"),
            simulated=bool(p.get("simulated", False)),
            aliases=tuple(normalise(a) for a in p["aliases"]),
            patterns=tuple(alias_pattern(a) for a in p["aliases"]),
        )
        for p in data["places"]
    )


def lookup_gazetteer(text: str, places: tuple[Place, ...] | None = None) -> Location | None:
    """The place with the longest matching alias. A building beats a landmark."""
    haystack = text.lower()
    best: tuple[tuple[int, int], Place] | None = None
    for place in places if places is not None else load_places():
        for alias, pattern in zip(place.aliases, place.patterns):
            if alias and pattern.search(haystack):
                rank = (1 if place.precision == "exact_address" else 0, len(alias))
                if best is None or rank > best[0]:
                    best = (rank, place)
    if best is None:
        return None
    p = best[1]
    return Location(lat=p.lat, lon=p.lon, place_id=p.id, place_name=p.name, precision=p.precision, simulated=p.simulated)


def locate(text: str) -> Location:
    return lookup_gazetteer(text) or UNKNOWN_LOCATION


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in metres (haversine)."""
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))
