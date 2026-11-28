# Spec Delta

## Purpose

Turns simulated citizen flood calls in Bangkok into a live list of incidents: one incident per emergency, every caller's evidence kept, counts never summed, and anything uncertain left for the command operator to decide.

## ADDED Requirements

### Requirement: Accept a call report
The system SHALL accept a call report with a call id, a received time and the spoken location, plus optional free text (what is happening), the answer about people at risk, and the caller's name. It SHALL reject a report with no call id or an empty location, naming the missing field. A time without a time zone SHALL be read as the local clock of the machine.

#### Scenario: Report without a location is rejected
- **WHEN** a report arrives with an empty location
- **THEN** it is rejected with an error naming the location field, and no incident changes

#### Scenario: Name is not required
- **WHEN** a report arrives without a caller name
- **THEN** it is accepted

#### Scenario: Repeated webhook
- **WHEN** the same call id is ingested twice
- **THEN** the second ingest returns the first result and adds no report

### Requirement: Extract facts with evidence
For each report the system SHALL extract: hazard (`flood`, `fire`, `hazard`, `other`), people trapped, people injured, vulnerable groups, road access (`blocked`, `open`, `unknown`), water level, and immediate danger. Every extracted fact SHALL carry a quote of the caller's own words. A count SHALL be a number or unknown; a hedged, vague or missing answer MUST stay unknown, and floor, room or house numbers MUST NOT be read as head counts.

#### Scenario: Demo caller A
- **WHEN** caller A says "Three people are trapped upstairs, including an elderly woman" and "The water is rising fast"
- **THEN** the hazard is flood, trapped is 3, the vulnerability is older adult, immediate danger is true, and each fact has a quote

#### Scenario: Demo caller B
- **WHEN** caller B says "The main road is flooded and blocked" and "I can see three people upstairs"
- **THEN** access is blocked and trapped is 3

#### Scenario: Hedged or vague answers
- **WHEN** a caller says "I think someone is trapped" or "Several people are trapped"
- **THEN** trapped is unknown, and immediate danger is true

#### Scenario: Floor numbers are not people
- **WHEN** a caller says "My grandmother is stuck on the 2nd floor"
- **THEN** trapped is 1

### Requirement: Extraction never blocks the call
The system SHALL try the language model first, with a hard deadline of a few seconds. If there is no API key, or the model fails, is late or returns invalid output, it SHALL use the keyword extractor and record the source as `fallback`, and it SHALL log why. Model quotes that do not appear in the caller's words SHALL be dropped.

#### Scenario: Slow model
- **WHEN** the model has not answered by the deadline
- **THEN** the report is extracted by keywords, marked `fallback`, and a warning is logged

#### Scenario: Invented quote
- **WHEN** the model returns a quote the caller never said
- **THEN** that quote is not kept as evidence

### Requirement: Locate from verified places only
The system SHALL resolve the spoken location against a curated gazetteer of verified landmarks and labelled simulated demo buildings, matching regardless of case and spacing. Each result SHALL state its precision (`exact_address`, `landmark` and so on) and whether it is simulated. The system MUST NOT send requests to a public geocoder. A location that matches nothing SHALL stay unconfirmed, with no coordinates.

#### Scenario: Building beats landmark
- **WHEN** the location is "Demo Building A near Wat Arun"
- **THEN** it resolves to Demo Building A, precision `exact_address`, simulated

#### Scenario: Unknown place
- **WHEN** the location matches no gazetteer entry
- **THEN** it is unconfirmed and has no coordinates

### Requirement: Link only on strong evidence
A report SHALL be linked to an open incident only when both name the same building, report the same hazard, and the report is within 60 minutes of the incident's latest report. A report within 200 m of an open incident with the same hazard, but without a confirmed same building, SHALL open a new incident marked as a possible duplicate of it. A different named building or an unconfirmed location SHALL never be linked automatically. Each ingest SHALL return a one-sentence reason for its decision.

#### Scenario: Two callers, one building
- **WHEN** caller A and, a minute later, caller B both name Demo Building A
- **THEN** caller B's report is linked to caller A's incident, the reason says "same building", and the incident has 2 reports

#### Scenario: Nearby but different building
- **WHEN** a flood report names Demo Building B, about 190 m from Demo Building A
- **THEN** it opens a separate incident that is not marked as a duplicate

#### Scenario: Landmark only
- **WHEN** two flood reports only say "near Wat Arun"
- **THEN** the second opens a new incident marked as a possible duplicate of the first

#### Scenario: Different hazard at the same building
- **WHEN** a fire report names the same building as an open flood incident
- **THEN** it opens a new incident

### Requirement: Combine facts without summing
An incident SHALL show each fact with the report it came from. People counts MUST NOT be summed: when reports agree the value is shown once, and when they disagree the incident SHALL mark a conflict and show every value. Road access SHALL be blocked if any report says blocked.

#### Scenario: Same three people
- **WHEN** caller A and caller B each report three people trapped
- **THEN** the incident shows 3 trapped, from 2 reports, with no conflict

#### Scenario: Three versus five
- **WHEN** one report says three trapped and another says five
- **THEN** the incident shows a conflict with the values 3 and 5, and no single number

### Requirement: Urgent review from the first report
An incident SHALL be marked `urgent_review` as soon as any report has someone trapped or injured, or describes immediate danger, without waiting for further calls. Otherwise it SHALL be marked `review`.

#### Scenario: First call is urgent
- **WHEN** caller A's report is ingested
- **THEN** the ingest result already has priority `urgent_review`

### Requirement: Operator can merge a possible duplicate
The system SHALL let the operator merge one open incident into another. All reports move to the target incident, its version goes up, and the source incident leaves the open list.

#### Scenario: Merge
- **WHEN** the operator merges a possible duplicate into the original incident
- **THEN** the original has both reports and the duplicate is no longer listed

### Requirement: Incident list as JSON, private by default
The system SHALL provide open incidents as a JSON list, newest first, with location and precision, facts with sources, each report's evidence and link reason, the version, and the current briefing. Caller names MUST be left out unless explicitly requested.

#### Scenario: Names hidden
- **WHEN** the dashboard reads the list without asking for private data
- **THEN** no caller name appears in it
