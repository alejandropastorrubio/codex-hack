# Map context sources

These files provide the offline geographic context for the analysis extent around Hat Yai. They are separate from the locally imported flood observations.

| File | Source and license | Transformation |
| --- | --- | --- |
| `context.json.gz` | [OpenStreetMap contributors via Geofabrik](https://download.geofabrik.de/asia/thailand.html), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Extract timestamp 27 November 2026 at 21:21 UTC. | Major and connecting roads, rivers, canals, and places with English labels, clipped to the Hat Yai extent. |
| `districts.json.gz` | [geoBoundaries Thailand ADM2 (2019)](https://www.geoboundaries.org/api/current/gbOpen/THA/ADM2/), supplied by the Royal Thai Survey Department and OCHA ROAP, [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/). | Full-resolution district geometry repaired where necessary and clipped to the same extent. |

Each file records the upstream URL and source checksum. To regenerate either map layer from a local copy of its source, pass `--osm /path/to/thailand.osm.pbf` or `--districts /path/to/pinned-adm2.geojson` to `scripts/prepare_flood_dashboard.py`. The regenerated files appear under `_local/flood-dashboard/`.
