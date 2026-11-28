"""Build the offline world outline from the pinned Natural Earth country archive."""

import argparse
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

import shapefile
from shapely import make_valid, orient_polygons, set_precision
from shapely.geometry import mapping, shape

NAME = "ne_110m_admin_0_countries"
SOURCE = f"https://naturalearth.s3.amazonaws.com/110m_cultural/{NAME}.zip"
SHA256 = "0f243aeac8ac6cf26f0417285b0bd33ac47f1b5bdb719fd3e0df37d03ea37110"
OUTPUT = Path(__file__).resolve().parents[1] / "web" / "world.geojson"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help=f"Local copy of {SOURCE}")
    args = parser.parse_args()
    archive = args.archive.read_bytes()
    if hashlib.sha256(archive).hexdigest() != SHA256:
        parser.error("The Natural Earth archive does not match the pinned 5.1.1 release.")

    with ZipFile(io.BytesIO(archive)) as files, shapefile.Reader(**{
        ext: io.BytesIO(files.read(f"{NAME}.{ext}")) for ext in ("shp", "shx", "dbf")
    }) as countries:
        features = [
            {
                "type": "Feature",
                "properties": {"name": record.record["NAME_EN"]},
                "geometry": mapping(orient_polygons(set_precision(
                    make_valid(shape(record.shape.__geo_interface__)), 0.0001,
                ))),
            }
            for record in countries.iterShapeRecords()
        ]
    data = {"type": "FeatureCollection", "features": features, "source": "Natural Earth 1:110m Admin 0 v5.1.1"}
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Prepared {len(features)} world outlines.")


if __name__ == "__main__":
    main()
