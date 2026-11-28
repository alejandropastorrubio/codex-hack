# Spec Delta

## Purpose

Help municipal staff explore where Thailand flood observations were mapped and compare likely flooded area across districts with clear coverage and source information.

## ADDED Requirements

### Requirement: Navigate a global basemap beneath flood observations

The dashboard SHALL provide a worldwide basemap, a world view control, and a way to return to the Hat Yai analysis extent. The basemap SHALL be independent of the flood dataset.

#### Scenario: Browse beyond Hat Yai
- **WHEN** the user opens the world view or pans beyond the analysis extent
- **THEN** the basemap remains visible outside the flood area
- **AND** the selected flood observation and its totals remain associated with the analysis extent

#### Scenario: Online map tiles are turned off or unavailable
- **WHEN** online tiles are turned off or fail to load
- **THEN** the dashboard shows a local world basemap and keeps the offline Hat Yai flood replay usable

### Requirement: Open a detailed historical flood dashboard

The dashboard SHALL present an English map and observation summary with local geographic context, administrative boundaries, a flood overlay, a legend, and visible attribution.

#### Scenario: Start the Hat Yai demonstration offline
- **WHEN** the prepared demo is opened without external connectivity
- **THEN** it shows the 23 November 2025 Hat Yai observation and its local context layers
- **AND** its map, legend, summary, and filters remain usable

#### Scenario: Use the dashboard on a phone
- **WHEN** the dashboard is opened in a narrow viewport
- **THEN** the user can reach the map, filters, observation metadata, and ranking without horizontal scrolling

### Requirement: Synchronize district selection across the dashboard

The dashboard SHALL use the same selected district for the map highlight, geographic filter, and area summary. It SHALL allow the user to clear the district selection and return to the observed-area overview.

#### Scenario: Select a district from the ranking
- **WHEN** the user selects a district row
- **THEN** the district is selected in the filter, highlighted and brought into view on the map, and its likely flooded area is shown in the summary

### Requirement: Select only supported observations

The dashboard SHALL list verified observations or periods available to the user. Each selection SHALL display the observation date or period, source, and geographic coverage and refresh the ranking and map together.

#### Scenario: Switch between prepared replays
- **WHEN** multiple verified replays are available and the user selects a different observation
- **THEN** the map, ranking, area total, source, and observation date reflect the new observation
- **AND** a district selection is cleared if that district is outside the new observation's mapped extent

#### Scenario: No authorized recent observation is configured
- **WHEN** no verified recent source is configured
- **THEN** the observation selector offers only the available historical observations

#### Scenario: An enabled recent observation becomes unavailable
- **WHEN** a verified recent selection cannot be loaded
- **THEN** the dashboard reports the failure, clears any stale recent values, and retains an explicitly labeled historical option

### Requirement: Calculate area without counting overlaps twice

The dashboard SHALL derive likely flooded area from merged flood geometry within the selected observation and geographic extent. It SHALL display area units and distinguish the mapped flood extent from damage estimates and areas that lack coverage.

#### Scenario: Source geometries overlap
- **WHEN** flood polygons overlap within the selected observation
- **THEN** their shared area is counted once in the overview and district totals

#### Scenario: Flood geometry extends beyond matched districts
- **WHEN** some observed flood geometry has no matching district boundary
- **THEN** the overview includes its area and identifies the portion unassigned to a district

#### Scenario: A district has coverage and no mapped flood geometry
- **WHEN** the selected district intersects the mapped extent and has no flood geometry
- **THEN** the dashboard reports that no flood was mapped within the covered portion of the district
