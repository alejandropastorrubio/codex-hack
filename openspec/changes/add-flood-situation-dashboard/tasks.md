# Tasks

## 1. Prepare the offline situation data

- [x] 1.1 Add the verified 4 December 2024 EOS-RS input to the replay preparation with its checksum, coverage label, local storage, and attribution. Preserve the existing 2025 import and replay route. Verify that both real snapshots contain flood geometry in the Hat Yai crop and produce distinct dates.
- [x] 1.2 Pin the Thai ADM2 input and prepare its local crop. Prepare an attributed local OpenStreetMap layer with roads, waterways, and useful place labels from a bounded extract or Thailand PBF. Verify the Hat Yai map contains real context geometry and that preparation can rerun from local inputs.
- [x] 1.3 Compute unioned likely flooded area for each observation, allocate district overlaps deterministically, and record leftover area. Test overlapping polygons, unmatched geometry, and a covered district with zero mapped flood. Compare the prepared 2025 totals with the toleranced checks in the design.

## 2. Serve and display the situation dashboard

- [x] 2.1 Serve the observation catalog, geographic context, and prepared observations as same-origin data. Verify the default replay and both dated entries, the absent recent mode without a verified feed, and clear errors for unavailable data.
- [x] 2.2 Build the English map and analysis layout with local map context, source and date, an area summary, and a district ranking. Verify the initial 2025 view at desktop and mobile widths and check the readability of the legend and units.
- [x] 2.3 Connect district selection across the map, selector, and ranking. Add date selection, consistent loading and empty states, and keyboard operation. Verify that selecting a district changes the focus and metric and that selecting the 2024 observation updates all data for that date.

## 3. Set source and integration boundaries

- [x] 3.1 If authorized GISTDA access is available, check the documented seven-day endpoint for geometry, dates, coverage, completeness, and terms. Wire only a verified result to the common observation selector and include a failure check. If the access or evidence is missing, record the limitation and confirm that historical mode remains independent.
- [x] 3.2 Document the future emergency-event contract with district IDs, time semantics, viewport bounds, permitted location precision, and event fields. Confirm the release makes no emergency-event requests and includes no caller information or example incidents. Update the setup and three-minute walkthrough to reflect the new replay workflow.

## 4. Verify the full demo

- [x] 4.1 Run the API and geometry tests, strict OpenSpec validation, and the cold browser smoke check with external requests blocked. Exercise both dates, keyboard filters, map-to-chart and chart-to-map selection, area and provenance updates, and desktop and mobile views. Record any independently checked recent mode or its disabled state.

## 5. Add the world basemap

- [x] 5.1 Add the worldwide basemap and offline fallback, keep flood layers and totals independent, and verify world view, reset, tile fallback, and the offline replay. Run the API and browser smoke checks.
