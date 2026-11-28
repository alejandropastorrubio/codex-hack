"""Prepare the local, dated Hat Yai flood replay from the publisher's archive."""

import argparse
import hashlib
import io
import json
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

import shapefile
from shapely import box, make_valid, orient_polygons
from shapely.geometry import mapping, shape

LOCAL = Path(__file__).resolve().parents[1] / "_local"
MAP_EXTENT = (100.25, 6.82, 100.65, 7.25)


@dataclass(frozen=True)
class ReplaySource:
    page: str
    folder: str
    archive: str
    sha256: str
    rights_id: str
    attribution_years: str
    product_scope: str
    output_file: str

    @property
    def url(self):
        return f"{self.page.removesuffix('.html')}/{self.folder}/{self.archive}.zip"


REPLAYS = {
    "2025-11-23": ReplaySource(
        page="https://sentinel-asia.org/EO/2025/article20251119TH.html",
        folder="EOS-RS_20251123_FPM_S1",
        archive="EOS-RS_20251123_FPM_S1_Thailand_Hat_Yai_Floods_v0.9_shp",
        sha256="2eba3864e7ac8a1d14d5c97e5c34c74def16542b2d537b10ce9fa34e2ad297ca",
        rights_id="10.34856/eos-rs_202511_thailand_hat_yai_floods",
        attribution_years="2024–2025",
        product_scope="Hat Yai and southern Thailand",
        output_file="hat-yai-replay.json",
    ),
    "2024-12-04": ReplaySource(
        page="https://sentinel-asia.org/EO/2024/article20241126TH.html",
        folder="EOS-RS_20241204_FPM_S1",
        archive="EOS-RS_20241204_FPM_S1_Songkhla_Satun_Thailand_Floods_v0.9_shp",
        sha256="032841eeb75693a3b36c73485514eabc6f8633a4f01d35c1520b761e41dc2f96",
        rights_id="10.34856/eos-rs_202411_thailand_floods",
        attribution_years="2024",
        product_scope="Songkhla and Satun provinces",
        output_file="hat-yai-replay-2024.json",
    ),
}


def polygon_parts(geometry):
    if geometry.geom_type == "Polygon" and not geometry.is_empty:
        yield geometry
    elif geometry.geom_type in {"MultiPolygon", "GeometryCollection"}:
        for part in geometry.geoms:
            yield from polygon_parts(part)


def prepare_replay(archive_data, observation_date="2025-11-23"):
    source = REPLAYS[observation_date]
    if hashlib.sha256(archive_data).hexdigest() != source.sha256:
        raise ValueError(f"The archive checksum does not match the pinned observation for {observation_date}.")

    extent = box(*MAP_EXTENT)
    features = []
    with ZipFile(io.BytesIO(archive_data)) as archive:
        files = {ext: io.BytesIO(archive.read(f"{source.archive}.{ext}")) for ext in ("shp", "shx", "dbf")}
        with shapefile.Reader(**files) as layer:
            for entry in layer.iterShapeRecords():
                if entry.record["DN"] != 100 or not extent.intersects(box(*entry.shape.bbox)):
                    continue
                geometry = make_valid(shape(entry.shape.__geo_interface__)).intersection(extent)
                for polygon in polygon_parts(geometry):
                    features.append({
                        "type": "Feature",
                        "geometry": mapping(orient_polygons(polygon)),
                        "properties": {},
                    })
    if not features:
        raise ValueError("The Hat Yai crop did not contain any flood polygons.")

    return {
        "mode": "replay",
        "coverageLabel": "Hat Yai and the surrounding area, Songkhla",
        "source": {
            "name": "Earth Observatory of Singapore – Remote Sensing Lab (EOS-RS)",
            "url": source.page,
            "attribution": f"EOS-RS · Contains modified Copernicus Sentinel data ({source.attribution_years})",
            "license": "CC BY-NC 4.0",
            "rightsMetadata": f"https://api.datacite.org/dois/{source.rights_id}",
            "version": "0.9",
        },
        "observation": {"date": observation_date},
        "provenance": {
            "archive": source.url,
            "sha256": source.sha256,
            "sensor": "Sentinel-1",
            "productScope": source.product_scope,
            "sourceCrs": "WGS84",
            "outputCrs": "WGS84, longitude then latitude",
            "class": "DN=100 (likely flooded)",
            "clipExtent": MAP_EXTENT,
            "transformation": "Repair invalid rings, clip to the map extent, retain polygon parts, orient for GeoJSON.",
        },
        "geojson": {"type": "FeatureCollection", "features": features},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Use an existing copy of the pinned ZIP.")
    parser.add_argument("--date", choices=REPLAYS, default="2025-11-23")
    args = parser.parse_args()
    source = REPLAYS[args.date]

    try:
        if args.source:
            archive_data = args.source.read_bytes()
        else:
            archive_data = subprocess.run(
                ["curl", "-fsSL", "--max-time", "30", "--max-filesize", "3000000", source.url],
                check=True,
                stdout=subprocess.PIPE,
            ).stdout
        replay = prepare_replay(archive_data, args.date)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Hat Yai import failed: {error}\n")

    output = LOCAL / source.output_file
    LOCAL.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LOCAL) as staging:
        prepared = Path(staging) / output.name
        with prepared.open("w", encoding="utf-8") as file:
            json.dump(replay, file, ensure_ascii=False, separators=(",", ":"))
        prepared.replace(output)
    print(f"Prepared {len(replay['geojson']['features']):,} polygons in _local/{output.name}.")


if __name__ == "__main__":
    main()
