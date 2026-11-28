# Spec Delta

## Purpose

Help Thai municipal staff explore satellite-derived flood observations and understand where, when, and how the displayed data was collected.

## ADDED Requirements

### Requirement: Explore the Hat Yai flood replay

The dashboard SHALL provide an English-language interactive map with English controls, map labels, status messages, and dates in the Gregorian calendar. The map SHALL include a historical flood overlay, a Hat Yai focus control, and a legend.

#### Scenario: Open the dashboard without credentials
- **WHEN** a user opens the dashboard with the historical fixture prepared and no GISTDA credential configured
- **THEN** the dashboard displays the recorded Hat Yai, Songkhla flood extent for 23 November 2025
- **AND** the user can focus on Hat Yai, pan and zoom, and toggle the flood overlay without credentials or a connection to GISTDA

### Requirement: Identify the source and observation period

The dashboard SHALL show the source, observation date or period when known, and whether the map shows recent observations or a historical replay. Displayed dates and times SHALL use Thailand local time when the source provides a date and time.

#### Scenario: Read the historical map
- **WHEN** the Hat Yai replay is displayed
- **THEN** the dashboard identifies it as a historical replay and shows the provider, observation date, and satellite detection limitation

#### Scenario: Read a recent observation with incomplete metadata
- **WHEN** the recent observation feed has no confirmed observation date
- **THEN** the dashboard shows that the observation date is unavailable and labels any retrieval timestamp separately

### Requirement: Open recent Thailand flood extent when enabled

The dashboard SHALL offer a seven-day Thailand flood view when its documented GISTDA integration has been verified and enabled. Only the historical replay SHALL be available when the integration is disabled.

#### Scenario: Select a successful recent observation
- **WHEN** a user selects the seven-day view and GISTDA returns valid flood observations
- **THEN** the dashboard displays the recent extent with GISTDA attribution and removes the replay overlay

### Requirement: Explain empty and unavailable observations

The dashboard SHALL distinguish a valid empty result from an unavailable source and keep the historical replay accessible.

#### Scenario: No flood features returned
- **WHEN** GISTDA returns a valid complete result with zero features
- **THEN** the dashboard states that no flood features were returned for the selected period and keeps the view labeled as recent

#### Scenario: Recent data cannot be retrieved
- **WHEN** the feed times out, rejects authorization, or returns unusable data
- **THEN** the dashboard states that the recent data is unavailable and displays the historical replay under its original date and source
