# Proposal

## Why

Thai municipal response staff need a quick way to see where satellites detected flooding and when the observations were made. For the Smart Urban Services track, a small English-language map can demonstrate that workflow using Hat Yai, Songkhla, a real Thai flood event with downloadable satellite data.

## What Changes

- Add an original map with a flood extent overlay, pan and zoom, a Hat Yai focus button for the replay, a legend, attribution, and observation dates in Thailand time.
- Ship one clearly labeled replay for 23 November 2025. Add a seven-day Thailand view using GISTDA's documented API when authenticated access and response format are verified.
- In the three-minute demo, open the map, focus on Hat Yai, toggle the overlay, and read the date and what the satellite data can tell us. Show the seven-day view only if the authorized feed is available.
- Out of scope: forecasts, evacuation routing, alerts, population or damage estimates, custom date ranges, account management, and copying GISTDA's visual design.

## Capabilities

### New Capabilities

- `flood-observation-map` — explore dated flood observations and distinguish current-feed data from historical replay.

### Modified Capabilities

## Impact

One Python process serves a static web client and a same-origin flood endpoint. Data comes from a locally prepared historical fixture and, when enabled, GISTDA's API. The beta needs no database or frontend build step.
