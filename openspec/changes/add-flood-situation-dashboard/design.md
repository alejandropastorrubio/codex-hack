# Design

## Context

The current dashboard serves a 23 November 2025 Hat Yai observation from a local clipped EOS-RS flood layer. The original Leaflet page uses a coarse Thailand outline and has no district or date comparison. Retain the existing replay command and endpoint for current callers. The main spec store is still empty. This change builds on the completed, unarchived `thailand-flood-dashboard` delta and adds a separate dashboard capability.

## Goals / Non-Goals

Keep one Python process and an English browser UI. Deliver an offline district map and two real replay dates, with the original observation as the default. A recent network-dependent view is optional. The emergency-event source is a later project and has no visible data or controls in this release.

## Decisions

### Show the map and evidence together

Use a compact header with the observation mode, then a wide map and an adjacent analysis pane. In the pane, keep the observation and district selectors near the likely flooded area, a ranked list with horizontal bars, and the source and method. On a phone, place the map first and put the same controls and analysis in the natural page flow. Start with the whole mapped Hat Yai area. A chart row, district selector, or map boundary picks the same district. The lift in geographic detail comes from real roads, canals, district outlines, place labels, and a visible map extent. Keep the app's own typography, color, and layout.

Keep Leaflet and the local Thailand outline. Under the flood and district layers, add a worldwide basemap that loads OpenStreetMap tiles for the visible map. Add Natural Earth world geometry beneath the tiles and keep the local Hat Yai roads, waterways, and labels for offline use. Users can turn off the online tiles, go to the world view, and reset to Hat Yai. The online map does not change the analysis extent or request other flood observations. Honor standard tile caching and display attribution. [OSM tile policy](https://operations.osmfoundation.org/policies/tiles/) · [Natural Earth terms](https://www.naturalearthdata.com/about/terms-of-use/)

Import the local OpenStreetMap context from a bounded extract or a local Thailand PBF. Crop and compress the offline export during preparation, keeping the boundary and OSM layers separate from the flood payload. [Geofabrik Thailand](https://download.geofabrik.de/asia/thailand.html) · [OSM attribution](https://www.openstreetmap.org/copyright)

### Pin two real observations

Use the existing 23 November 2025 EOS-RS Sentinel-1 snapshot and the EOS-RS v0.9 snapshot for Songkhla and Satun acquired on **4 December 2024**. The second shapefile ZIP was downloaded and inspected. It contains 47,126 `DN=100` polygons in WGS84, of which 8,930 intersect the existing Hat Yai crop `[100.25, 6.82, 100.65, 7.25]`. Its SHA-256 is `032841eeb75693a3b36c73485514eabc6f8633a4f01d35c1520b761e41dc2f96`. Record the provider, date, sensor, product scope, crop, and source checksum per observation. The EOS-RS DOI records list CC BY-NC 4.0. Use the derived replay locally for the demo and keep it out of git. [2024 event and download](https://sentinel-asia.org/EO/2024/article20241126TH.html) · [2024 rights metadata](https://api.datacite.org/dois/10.34856/eos-rs_202411_thailand_floods) · [2025 event and download](https://sentinel-asia.org/EO/2025/article20251119TH.html)

Label the rectangle as the map's analysis extent. Where the product supplies a reliable observation footprint, keep it separate from that rectangle. Without a known survey footprint, describe a zero as no flood mapped in the view and avoid implying the whole district was observed. Never display percentage change between dates without verifying comparable survey coverage and methods.

For GISTDA, prioritize one authenticated seven-day response and verify the source date or period, geographic coverage, completeness, and display terms before enabling it. Add further published windows only after equivalent checks. There is no GISTDA credential configured in the checkout. Preserve the documented replay-only behavior if access is still unavailable. Do not add a speculative live adapter from the public dashboard's internal requests. [GISTDA flood API](https://disaster.gistda.or.th/services/open-api?type=flood)

### Build area summaries during preparation

Use versioned geoBoundaries Thailand ADM2, 2019, boundary ID `THA-ADM2-78962969`, with CC BY 3.0 IGO attribution. Select only districts intersecting the analysis crop. The publisher's full-resolution snapshot is about 266 MB. Reuse a local copy for preparation or package a small permitted geographic subset with provenance. Keep the simplified 8.46 MB dataset for visual comparison only unless accuracy against the full-resolution geometry is verified. Both datasets share the district IDs used by the selector. [Thailand ADM2 source and download metadata](https://www.geoboundaries.org/api/current/gbOpen/THA/ADM2/)

Repair polygon geometry and dissolve overlaps for each observation. Intersect the union with district boundaries and compute area in an equal-area CRS such as EPSG:6933. Verify district geometries against one another and allocate any overlapping boundary area once with a deterministic rule, or reject an ambiguous input that would materially double count. Report unassigned flood area separately. Retain square metres before rounding the UI to km². Keep the geometric operations in preparation or on the server so the page displays results from the same observation object and metric.

Exploration sanity check using the pinned full-resolution boundaries and current 2025 replay yielded **143.165 km²** in the map crop before allocating area to districts. The leading intersecting areas were Hat Yai **72.968 km²**, Mueang Songkhla **17.574 km²**, and Bang Klam **15.541 km²**. Use these as toleranced verification values for that pinned input. These figures describe mapped flood water in this crop.

### Use one observation and district across both views

Publish a small same-origin observation catalog. Each entry has a stable ID, source, observation date or period, mode, and coverage. On selection, fetch the matching flood overlay and the area data for that observation, commit the result as one state transition, and discard superseded responses. Use stable district IDs from the boundary data and filter the map and metrics consistently. If the new observation does not contain the selected district, clear it and restore the new observation's overview. Render loading, empty, and invalid states explicitly.

### Provide a future emergency-event contract

Reserve a documented separate layer and query contract that reads the current map bounds, selected district ID, and time window. A later adapter can return an opaque event ID, event time, category, and permitted location precision as separate features. Where a district-level location is the permitted precision, represent it as a district reference or aggregate, without placing a precise pin. Keep provider query semantics behind the adapter and store no caller-identifying fields in the dashboard contract. Mark timestamps, coordinate order, and coverage semantics in the interface documentation. No call requests, endpoint, UI toggle, or synthetic call counts ship here.

## Risks / Trade-offs

- The two observations represent separate flood events. Any difference in detection coverage can change the apparent area independently of the flood itself.
- Local imports make replay independent of venue internet but must be completed once before the demo. Keep assets narrow and use a cold browser test to detect inadvertent external dependencies.
- The area calculation is a geometric estimate of likely inundation. It does not measure water depth, confirm damage, or establish road passability.
