# Architecture

Thailand Flood Atlas runs on one local Python process. Leaflet draws Natural Earth world and Thailand outlines and the local road, waterway, district, and flood layers. The optional online basemap loads OpenStreetMap tiles for the visible area beneath the flood data. The local layers remain usable when the tiles are unavailable or when the app opens with `?basemap=offline`. [Map context and attribution](../fixtures/map-context/README.md) · [OpenStreetMap tile policy](https://operations.osmfoundation.org/policies/tiles/)

The bundled world outline is Natural Earth Admin 0 Countries v5.1.1 at 1:110m, available in the public domain. To reproduce it, download the pinned archive and run `uv run python scripts/prepare_world_basemap.py /path/to/ne_110m_admin_0_countries.zip`. [Natural Earth download](https://www.naturalearthdata.com/downloads/110m-cultural-vectors/110m-admin-0-countries/) · [Natural Earth terms](https://www.naturalearthdata.com/about/terms-of-use/)

The [import script](../scripts/import_hat_yai.py) verifies both pinned EOS-RS archives, retains the likely flooded class, and clips it to the Hat Yai analysis extent. The [preparation script](../scripts/prepare_flood_dashboard.py) dissolves overlaps before assigning flood geometry to district boundaries. It reports leftover area as unassigned. Area is calculated in EPSG:6933 and stored in square metres. The browser rounds for display.

The analysis extent is a map crop. A district total covers the part within that crop, and unmapped water remains possible. The 2024 and 2025 snapshots represent separate events. Differences in survey coverage limit comparisons between the totals.

| Route | Payload |
| --- | --- |
| `GET /api/flood/catalog` | Available verified observations, dates, and default observation ID |
| `GET /api/flood/observations/{id}` | Selected observation, provenance, allocated area, and flood geometry with district IDs |
| `GET /api/flood/districts` | Clipped administrative boundaries and attribution |
| `GET /api/flood/context` | Local road, waterway, and place context |
| `GET /api/flood/replay` | Original 2025 replay and provenance for existing callers |

The browser commits the new observation, summary, and map layer together. A district can be selected from the map, dropdown, or ranking. The [emergency-event integration contract](emergency-events.md) describes how the next layer can use the same selection.

## GISTDA recent observations

GISTDA publishes a seven-day feature endpoint at `https://api-gateway.gistda.or.th/api/2.0/resources/features/flood/7days`. It uses an `API-Key` HTTP header. A request with `limit=1&offset=0` and no key returned HTTP 407 with `Authentication Required`. An authorized key was unavailable in this checkout on 28 November 2026. [GISTDA flood API](https://disaster.gistda.or.th/services/open-api?type=flood)

The two historical snapshots are available independently of GISTDA. The recent view is disabled pending an authorized response check. Before enabling it, verify the JSON shape, coordinates, observation metadata, pagination completeness, payload size, and display terms. [Situation dashboard design](../openspec/changes/add-flood-situation-dashboard/design.md)
