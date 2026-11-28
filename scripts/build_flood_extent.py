# /// script
# requires-python = ">=3.12"
# dependencies = ["rasterio>=1.4", "shapely>=2.0", "numpy>=1.26"]
# ///
"""Build web/command/flood-extent.json from the EOS-RS Flood Proxy Map for Bangkok, 29 September 2026.

Source: Earth Observatory of Singapore - Remote Sensing Lab (EOS-RS), "Flood Proxy Map: Bangkok, Thailand, Floods,
29 September 2026, v0.8", from Copernicus Sentinel-1 radar acquired on 27 September 2026 (pre-event baseline
11 Jan to 3 Sep 2026). Licence CC BY 4.0. Credits: EOS-RS, contains modified Copernicus Sentinel data (2026).
  HDX:   https://data.humdata.org/dataset/eos-rs-thailand-flood-bangkok-sep-2026
  EOS:   https://sf.earthobservatory.sg/event/EOSRS_2026_016_THA_FL_202609_Bangkok

The GeoTIFF marks likely-flooded 30 m pixels with band 1 == 100. To stay under ~1.5 MB the map layer is aggregated
to 60 m cells (drawn when at least two of their four pixels were flagged), specks under MIN_PIXELS are dropped and
outlines are simplified by less than a cell. Distances to the demo places are measured on the full 30 m product. A pixel without water is "not detected", not "dry" (radar misses water between buildings).

Run:  uv run --script scripts/build_flood_extent.py /path/to/eosrs_2026_016_tha_fl_20260929_fpm_s1_bangkok_v0.8.zip
"""

import hashlib
import json
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import shapes
from shapely.geometry import Point, mapping, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "command" / "flood-extent.json"
SHA256 = "0051978b2694e8f724ca950da6e7098307aff335aadc4f8238a52eec497f2f26"
TIF = "EOSRS_2026_016_THA_FL_20260929_FPM_S1_Bangkok_v0.8.tif"
# The radar footprint ("white polygon") from the product's KMZ, lng/lat.
FOOTPRINT = [[100.131623, 13.442557], [100.180689, 14.027859], [100.916685, 14.006913], [100.897059, 13.433012], [100.131623, 13.442557]]
MIN_PIXELS = 9          # drop isolated specks under ~0.8 ha (about 3 x 3 pixels)
SIMPLIFY_DEG = 0.0004   # ~45 m, under one 60 m cell
DEMO_PLACES = {         # from scripts/build_command_scenario.py
    "Asok junction": (13.7372, 100.5603),
    "Sukhumvit Soi 4 / Nana": (13.7405, 100.5550),
    "Ratchada x Lat Phrao": (13.8066, 100.5740),
    "Ramkhamhaeng Soi 24": (13.7545, 100.6170),
    "On Nut BTS": (13.7057, 100.6010),
}

SOURCE = {
    "name": "EOS-RS Flood Proxy Map, Bangkok, v0.8",
    "publisher": "Earth Observatory of Singapore - Remote Sensing Lab (EOS-RS)",
    "observed": "2026-09-27",
    "published": "2026-09-29",
    "sensor": "Copernicus Sentinel-1 SAR, change detection against 11 Jan to 3 Sep 2026",
    "licence": "CC BY 4.0",
    "credit": "EOS-RS, contains modified Copernicus Sentinel data (2026)",
    "url": "https://data.humdata.org/dataset/eos-rs-thailand-flood-bangkok-sep-2026",
    "event": "https://sf.earthobservatory.sg/event/EOSRS_2026_016_THA_FL_202609_Bangkok",
    "caveat": "Preliminary. Likely-flooded 30 m pixels; less reliable in built-up and vegetated areas. No pixel does not mean no water.",
}


def metres(a, b):
    (la1, lo1), (la2, lo2) = a, b
    return (((lo2 - lo1) * 111_320 * np.cos(np.radians((la1 + la2) / 2))) ** 2 + ((la2 - la1) * 110_540) ** 2) ** 0.5


def main(archive):
    data = Path(archive).read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        sys.exit("Archive checksum does not match the pinned EOS-RS product.")
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(archive) as z:
            z.extract(TIF, tmp)
        with rasterio.open(Path(tmp) / TIF) as src:
            mask = (src.read(1) == 100).astype(np.uint8)
            transform = src.transform
    # Distances to the demo places use the full 30 m product.
    parts = [shape(g) for g, v in shapes(mask, mask=mask.astype(bool), transform=transform, connectivity=8) if v == 1]
    # The map layer is aggregated to 60 m to stay small: a 60 m cell is drawn when at least half of its four 30 m
    # pixels were flagged. Specks under MIN_PIXELS 30 m pixels are dropped.
    h, w = (mask.shape[0] // 2) * 2, (mask.shape[1] // 2) * 2
    blocks = mask[:h, :w].reshape(h // 2, 2, w // 2, 2).sum(axis=(1, 3))
    coarse = (blocks >= 2).astype(np.uint8)
    coarse_transform = transform * transform.scale(2, 2)
    cell = abs(transform.a * transform.e)
    polys = [shape(g) for g, v in shapes(coarse, mask=coarse.astype(bool), transform=coarse_transform, connectivity=8) if v == 1]
    polys = [p for p in polys if p.area >= MIN_PIXELS * cell * 0.999]
    merged = unary_union(polys).simplify(SIMPLIFY_DEG, preserve_topology=True)
    drawn = [g for g in getattr(merged, "geoms", [merged]) if not g.is_empty and g.area > 0]
    features = [{"type": "Feature", "properties": {}, "geometry": rounded(mapping(g))} for g in drawn]
    features.append({"type": "Feature", "properties": {"footprint": True}, "geometry": {"type": "Polygon", "coordinates": [FOOTPRINT]}})

    near = {}
    for name, (lat, lng) in DEMO_PLACES.items():
        pt = Point(lng, lat)
        d = min(metres((lat, lng), (q.y, q.x)) for q in (p.exterior.interpolate(p.exterior.project(pt)) for p in parts))
        inside = any(p.contains(pt) for p in parts)
        near[name] = 0 if inside else round(float(d))
    out = {"type": "FeatureCollection", "source": SOURCE, "nearestDetectionMetres": near, "features": features}
    OUT.write_text(json.dumps(out, separators=(",", ":")))
    print(f"{OUT.relative_to(ROOT)}: {len(drawn)} polygons, {OUT.stat().st_size / 1e6:.2f} MB")
    for name, d in near.items():
        print(f"  {name}: nearest detected flood pixel {d} m")


def rounded(geom):
    def r(c):
        return [round(c[0], 4), round(c[1], 4)] if isinstance(c[0], float) else [r(x) for x in c]
    return {"type": geom["type"], "coordinates": r(geom["coordinates"])}


if __name__ == "__main__":
    main(sys.argv[1])
