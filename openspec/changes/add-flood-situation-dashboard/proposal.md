# Proposal

## Why

Thai municipal staff need to see which areas a flood observation covers, compare districts, and understand the evidence behind the numbers. The current Hat Yai replay shows flood geometry and a date but offers little geographic context or analysis.

## What Changes

- Build an original English dashboard with a worldwide basemap, administrative boundaries, a district selector, an observation selector, and a linked area ranking. Keep the replay usable offline.
- Calculate likely flooded area for the displayed observation and selected district, account for overlap, and show coverage, date, source, and uncertainty beside the result.
- Add verified dated observations where usable data and display terms permit. Enable recent GISTDA views only when authenticated data passes the coverage and provenance checks.
- Document how a later emergency-call event feed can use the dashboard's map, observation time, and district filters as a separate layer.
- In the three-minute demo, open the Hat Yai replay, read the area summary, and select a district in the ranking to highlight it on the map.
- Out of scope: connecting a call feed, displaying caller information, issuing dispatch instructions, forecasting, and estimating households affected.

## Capabilities

### New Capabilities

- `flood-situation-dashboard`: inspect a dated flood observation, compare mapped area across districts, and navigate between verified observations.

### Modified Capabilities

## Impact

Extends the local Python and Leaflet app, replay preparation, and browser verification. Builds on the completed `thailand-flood-dashboard` change and preserves the replay endpoint and provenance.
