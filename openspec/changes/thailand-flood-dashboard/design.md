# Design

## Context

The repo has Python 3.12 and uv scaffolding. It has no app entry point, map, database, or published capability specs. The beta should come up in one command after preparing the historical fixture and should run during the pitch even if the venue loses internet access.

## Goals / Non-Goals

- Run a small English-language map from one local Python process.
- Make the historical demonstration deterministic. Add recent observations through one authorized GISTDA endpoint when usable.
- Keep map artifacts local. Defer web frameworks, frontend build tooling, a tile server, storage services, and forecasting.

## Decisions

### Observed GISTDA behavior

On 28 November 2026, the public flood dashboard showed a Thailand map, location filtering, preset date windows and a custom date range. Its summary cards broke down estimated flooded area in rai, population, homes, rice fields, and other affected infrastructure. The page described those estimates as approximate and awaiting field verification. Browser traffic showed separate same-origin requests under `/app-api/services/flood/{1day,3days,7days,30days}` and separate tile and STAC requests. These observations explain the product's map-plus-summary behavior. The integration will use the agency's published API contract. [GISTDA flood dashboard](https://disaster.gistda.or.th/flood)

Keep pan and zoom, a focus button, a flood overlay toggle, and an observation date. Use an original layout with a header, a shallow control bar above the map, and a source and status strip. Offer a single historic event and optionally one recent window. A polygon drawn over a location indicates satellite-derived evidence, with coverage and detection limits. The beta omits area and impact totals because the map payload alone does not establish a deduplicated area or an exposure model.

### Documented GISTDA integration

| Item | Published contract or observed response |
| --- | --- |
| Base URL | `https://api-gateway.gistda.or.th/api/2.0/resources` |
| First route | `GET /features/flood/7days` with `Accept: application/json` |
| Access | Swagger names the request header `API-Key`. An anonymous GET returned HTTP 407 with `Authentication Required`. Register through the GISTDA gateway. |
| Query parameters | `limit` defaults to 1 and `offset` defaults to 0. The service accepts a bounding box and Thai admin codes `pv_idn`, `ap_idn`, and `tb_idn`. |
| Other documented products | 1-, 3-, and 30-day feature routes and WMS, WMTS, and TMS map services. |
| Unverified | Authenticated JSON structure, supported page sizes, completion semantics, geographic coverage, coordinate reference, timestamps, and terms for displaying responses. |

Sources: [GISTDA flood API and Swagger](https://disaster.gistda.or.th/services/open-api?type=flood), [GISTDA Gateway](https://api-gateway.gistda.or.th/v2), [GISTDA dataset listing](https://opendata.gistda.or.th/en/dataset/flood-disaster-data).

Start the live check with `limit=1&offset=0`. With an authorized key, inspect the response and verify the points or polygons, coordinate order against a known Thai location, real observation fields, and pagination before writing an adapter. Enable the nationwide seven-day control only when the complete data can fit within the beta's request and rendering limits. As starting limits use 8 seconds per refresh, 5 MiB total decoded response, and at most 10 pages. A page that looks short or a successful HTTP status by itself does not establish completeness. If the endpoint cannot provide a complete nationwide overlay within those limits, ship the replay and leave the live control disabled. Document the measured result. No basemap or overlay request sends the key from the browser.

### Replay and all-local map

Use the Earth Observatory of Singapore Remote Sensing Lab Flood Proxy Map v0.9 for Hat Yai, Songkhla, observed by Sentinel-1 on 23 November 2025. I downloaded the 1,670,876-byte shapefile ZIP published via Sentinel Asia and confirmed the four expected GIS files. The dataset DOI metadata states CC BY-NC 4.0. Credit EOS-RS and modified Copernicus Sentinel data, retain the version and observation date, and record the conversion. Keep the real replay local unless redistribution for the intended use is confirmed. A documented one-time import from the source allows subsequent demos without internet. [Sentinel Asia event and downloads](https://sentinel-asia.org/EO/2025/article20251119TH.html) · [DataCite rights metadata](https://api.datacite.org/dois/10.34856/eos-rs_202511_thailand_hat_yai_floods)

The source archive declares WGS84 and contains a polygon layer with 9,172 records. Its bounding box covers more of southern Thailand than Hat Yai alone. The downloaded ZIP has SHA-256 `2eba3864e7ac8a1d14d5c97e5c34c74def16542b2d537b10ce9fa34e2ad297ca`. Inspect the attribute values before exporting the likely flooded shapes as WGS84 GeoJSON with longitude first. Crop to a documented Hat Yai-area map extent if needed, and compare the result with the publisher's reference map. Record the source URL, checksum, CRS, any clipping or simplification, attribution, and observation date alongside the fixture. Keep a compact, clearly synthetic polygon fixture in git for tests. The test fixture must be separate from the historical replay.

Serve a pinned local Leaflet build and a small local Thailand outline with a labeled Hat Yai marker. This gives the map context even with no external tiles. Use Natural Earth for the coarse outline and preserve the library license with the vendored build. [Natural Earth terms](https://www.naturalearthdata.com/about/terms-of-use/) · [Leaflet downloads](https://leafletjs.com/download.html)

### App and data flow

```text
Browser: static HTML, CSS, JS, Leaflet and local Thailand outline
     |
     +-- GET /api/flood/replay ----> local prepared GeoJSON and provenance
     |
     +-- GET /api/flood/recent ----> fixed GISTDA gateway route, when enabled
```

Run `uv run python -m codex_hack` on loopback. Use a small Python HTTP server for this local beta. Serve only `web/` assets and explicit read-only API routes, and read fixtures by fixed paths. Use the repo's dotenv dependency to read an optional `GISTDA_API_KEY`. Add an empty entry to `.env.example` during implementation. The optional recent endpoint uses a fixed upstream host and path. Keep the name and value out of the client, logs, and error messages.

Use a small JSON response with `mode`, `coverageLabel`, `source` (name, URL and attribution), `observation` (date or range, nullable), `fetchedAt` (recent only), and a GeoJSON `FeatureCollection`. Return a disabled response when the integration is off and a temporary failure when the upstream rejects, times out, exceeds limits, returns an invalid body, or cannot establish completeness. Never infer observation time from HTTP response headers, the time we fetched the layer, or the user's clock.

Load replay on first open. With live enabled, the user can switch to the national view and retry after a failure. Cache successful complete recent results in process for five minutes and avoid periodic polling. A valid empty result tells the user that no features were returned. An upstream error surfaces a recent-data-unavailable message while keeping the historical date, provider and overlay visible. A missing local fixture produces a short setup message in the local beta and fails the demo smoke check.

### Demo and release

1. Open the English interface from a fresh browser session. The local map shows the replay date, Hat Yai marker and source.
2. Focus on Hat Yai, toggle the overlay off and on, and explain what an observation can and cannot establish at street level.
3. If the authorized feed has passed the checks, switch to the seven-day view. Demonstrate the replay with external network access disabled either way.

Validate with a fresh local launch, a small-screen viewport and a blocked internet connection. With a simulated upstream, cover recent success, empty success, missing observation dates, auth rejection, timeout, and partial pagination. If a credential is supplied, repeat the recent success check against the authorized service and log the sanitized result. Release the replay independently by leaving the optional live integration disabled. Any hosted release is separate from the local hackathon beta.

## Risks / Trade-offs

- GISTDA's open-data catalog does not specify a license. Check gateway terms for display and caching before a public launch. The local beta stays usable with the historical replay.
- Preliminary satellite detection can miss flooded urban or vegetated areas. Show the limit beside the legend and avoid claims about local water depth or road passability.
- A coarse local basemap gives geographic orientation but limited neighborhood detail. Add a street basemap only if the demo user cannot locate the area with the marker and flood layer.
- A mapped flood area is less expensive to ship than a reliable population or damage estimate. Do not infer those figures from the rendered polygons.
