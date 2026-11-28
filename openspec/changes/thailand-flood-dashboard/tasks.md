# Tasks

## 1. Prepare the historical input

- [x] 1.1 (20–30 min) Document a one-time Hat Yai import into the ignored local data directory. Pin the Sentinel Asia source and checksum, inspect the source attributes, export the intended flood class as WGS84 GeoJSON, and record version, date, rights, attribution and transformation details. Open the output beside the provider's map to verify bounds and shape. Include a small, clearly synthetic fixture for tests.
- [x] 1.2 (15–25 min) Add a loopback Python entry point serving static assets and the prepared replay through `/api/flood/replay`. Check that the endpoint returns the expected geometry, source and date, and that missing local data returns a setup message. Document the exact import and run commands in the README.

## 2. Build the Hat Yai map

- [x] 2.1 (30–45 min) Add the original Leaflet page with local assets and Thailand outline. Wire the Hat Yai focus control, overlay toggle, legend, source, date and observation limitation. Verify the replay draws around the intended location and the controls work with external network access blocked.
- [x] 2.2 (10–20 min) Check the replay on desktop and mobile widths. Verify keyboard access to the controls and that status, attribution and observation date stay legible in both views.

## 3. Verify and optionally add GISTDA recent observations

- [x] 3.1 (15–25 min, excluding time to acquire a key) If an authorized key is available, inspect one documented response and test pagination, limits, completeness, attribution terms and metadata. Record a sanitized example and a decision on enabling the seven-day view. If access is unavailable or the feed fails the gates, document the reason and keep the replay release independent.
- [x] 3.2 (30–45 min, conditional on 3.1 passing) Add the same-origin recent route, normalized response, bounded fetch, five-minute cache, and view switch. Verify with controlled success, empty, undated, malformed, timeout, auth error and partial-pagination responses. Run an authorized smoke check and verify no API key appears in served content, browser requests or logs. If the live view is unavailable, document the disabled mode in place of the live route.

## 4. Rehearse the beta

- [x] 4.1 (15–25 min) Run the automated tests and a fresh-launch demo smoke check with external networking blocked. Confirm the attribution and event date, Hat Yai focus, and overlay toggle. If recent is enabled, run the separate authorized check and verify a simulated failure returns to the labeled replay. Record the working run command and a three-minute demo script.

## 5. Use English throughout the demo

- [x] 5.1 Translate the interface, accessibility labels, replay metadata, and demo instructions into English. Use Gregorian dates with Thailand local time. Regenerate the replay and run the API tests and the offline browser smoke check at desktop and phone widths.
