# Spec Delta

## Purpose

Turns one incident into the short spoken briefing the AI reads to the command operator (FloodLink stage 3), so the operator hears the combined facts once, including what is unknown or disputed, before approving any response.

## ADDED Requirements

### Requirement: Brief the operator from incident facts
The system SHALL produce an English briefing stating: how many callers, the people trapped, the place, each caller's added details credited to that caller, how long ago the first report came in, how precise the location is, the kind of unit recommended, and the incident id.

#### Scenario: Demo briefing
- **WHEN** a briefing is requested for the demo incident with callers A and B, two minutes after the first report
- **THEN** it says two callers report three people trapped at Demo Building A near Wat Arun, caller one reports an elderly person, caller two reports blocked road access, the first report was two minutes ago, the location is not verified on site, a water-rescue unit is recommended, and the incident id

### Requirement: Only reported facts, never a unit or an ETA
The briefing MUST contain only facts from the incident's reports. It SHALL say when the number trapped is unknown, and when callers disagree. It SHALL recommend a kind of unit only, never a specific unit, an ETA, or that help is on the way.

#### Scenario: Unknown people
- **WHEN** no caller said whether anyone is trapped
- **THEN** the briefing says so, and gives no number

#### Scenario: Conflict
- **WHEN** callers report three and five people trapped
- **THEN** the briefing says they disagree on how many, three and five

#### Scenario: No unit named
- **WHEN** a briefing is produced for the demo incident
- **THEN** it names no unit, no ETA, and does not say help is on the way

### Requirement: Versioned snapshot
A briefing SHALL be returned with the incident id, the incident version and the time it was generated. The same version at the same time SHALL give the same text, and a new report SHALL raise the version.

#### Scenario: Late caller during the operator call
- **WHEN** a briefing is taken at version 1 and caller B's report then links to the incident
- **THEN** the next briefing has version 2 and now mentions the blocked road

### Requirement: Short enough to speak
The briefing SHALL be at most 600 characters. When it is longer, caller details SHALL be dropped first, starting with the latest; the headline, location precision, recommendation and incident id SHALL always stay.

#### Scenario: Fifteen callers
- **WHEN** a briefing is requested for an incident with fifteen reports
- **THEN** it is at most 600 characters and still has the headline, the recommendation and the incident id
