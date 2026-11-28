# /// script
# requires-python = ">=3.12"
# dependencies = ["shapely>=2.0"]
# ///
"""Extend web/command/flood-extent.json past the radar footprint with SIMULATED flood, for the demo map only.

The EOS-RS product (built by scripts/build_flood_extent.py) covers one quadrilateral around Bangkok. Outside it there
is no observation, so the map showed a hard-edged rectangle. This script fills a band beyond the west, north and east
edges by mirroring the real patches near each edge across that edge (corners: mirrored twice), so the pattern runs on
without a seam. South is left alone: past the south edge is mostly the Gulf.

Every added feature carries {"simulated": true}. It is not an observation and must never be presented as one; the
source block gains a "simulated" note that the map attribution shows. Idempotent: earlier simulated features are
dropped before new ones are added.

Run:  uv run --script scripts/extend_flood_extent.py
"""

import json
import math
import random
from pathlib import Path

from shapely import affinity, make_valid
from shapely.geometry import LineString, Polygon, mapping, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "web" / "command" / "flood-extent.json"
BAND_DEG = 0.30   # the farthest the simulated band can reach past an edge (~33 km)
KEEP = 0.85       # share of mirrored patches kept, so the band is not an exact mirror image
SEED = 27


def reflect(geom, a, b):
    """Mirror a geometry across the infinite line through points a and b."""
    (x1, y1), (x2, y2) = a, b
    dx, dy = x2 - x1, y2 - y1
    n = dx * dx + dy * dy
    m00, m01 = (dx * dx - dy * dy) / n, 2 * dx * dy / n
    m10, m11 = m01, (dy * dy - dx * dx) / n
    xoff = x1 - (m00 * x1 + m01 * y1)
    yoff = y1 - (m10 * x1 + m11 * y1)
    return affinity.affine_transform(geom, [m00, m01, m10, m11, xoff, yoff])


def fades_in(geom, footprint, rng):
    """Thin the band out with distance so it ends in a ragged, uneven edge instead of a straight line.
    The reach wobbles along the edge (a few overlapping waves), and patches thin out over the outer part of it."""
    c = geom.centroid
    x, y = c.x, c.y
    wave = (math.sin(x * 9.0 + 1.3) * 0.45 + math.sin(y * 13.0 + 0.7) * 0.35
            + math.sin((x + y) * 27.0 + 2.1) * 0.2 + math.sin((x - y) * 53.0) * 0.12)
    reach = BAND_DEG * (0.55 + 0.4 * wave)                 # 0.15 to 0.30 degrees, varying along the edge
    d = footprint.exterior.distance(c) / max(reach, 1e-6)  # 0 at the radar edge, 1 at the local reach
    keep = 1.0 if d < 0.35 else max(0.0, 1 - (d - 0.35) / 0.65) ** 1.6
    return rng.random() < keep


def rounded(geom):
    def r(c):
        return [round(c[0], 4), round(c[1], 4)] if isinstance(c[0], float) else [r(x) for x in c]
    return {"type": geom["type"], "coordinates": r(geom["coordinates"])}


def main():
    data = json.loads(PATH.read_text())
    feats = [f for f in data["features"] if not f["properties"].get("simulated")]
    fp_feat = next(f for f in feats if f["properties"].get("footprint"))
    footprint = Polygon(fp_feat["geometry"]["coordinates"][0])
    real = [make_valid(shape(f["geometry"])) for f in feats if not f["properties"]]
    sw, nw, ne, se = [tuple(p) for p in fp_feat["geometry"]["coordinates"][0][:4]]
    edges = {"west": (sw, nw), "north": (nw, ne), "east": (ne, se)}
    rng = random.Random(SEED)

    def mirrored(polys, edge):
        a, b = edges[edge]
        line = LineString([a, b])
        near = [p for p in polys if line.distance(p.centroid) <= BAND_DEG]
        return [reflect(p, a, b) for p in near if rng.random() < KEEP]

    west, north, east = (mirrored(real, e) for e in ("west", "north", "east"))
    corners = mirrored(north, "west") + mirrored(north, "east")
    reach = footprint.buffer(BAND_DEG, join_style="round")
    outside = reach.difference(footprint)
    added = unary_union(west + north + east + corners).intersection(outside)
    added = [g for g in getattr(added, "geoms", [added]) if g.geom_type == "Polygon" and g.area > 0]
    added = [g for g in (p.simplify(0.0001, preserve_topology=True) for p in added) if g.area > 0]
    added = [g for g in added if fades_in(g, footprint, rng)]
    sim = [{"type": "Feature", "properties": {"simulated": True}, "geometry": rounded(mapping(g))} for g in added]

    data["features"] = [f for f in feats if not f["properties"].get("footprint")] + sim + [fp_feat]
    data["source"]["simulated"] = ("Outside the radar footprint the blue is simulated for the demo "
                                   "(real edge patches mirrored outward), not observed.")
    PATH.write_text(json.dumps(data, separators=(",", ":")))
    print(f"{PATH.relative_to(ROOT)}: {len(real)} observed + {len(sim)} simulated polygons, "
          f"{PATH.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
