# Spec Delta

## Purpose

Turns individual emergency call reports from Bangkok residents into a live list of incidents, so calls about the same event are counted once, placed on the map and coloured by type.

## ADDED Requirements

### Requirement: Accept a call report
The system SHALL accept a call report with: call id, received time, caller name, what is happening (Thai text), location as spoken (Thai text), and people trapped or injured as spoken (Thai text, may be empty). It SHALL reject a report that has no call id or an empty location, naming the missing field.

#### Scenario: Complete report is accepted
- **WHEN** a report from สมชาย arrives with location "ตรงข้ามตลาดคลองเตย ถนนพระรามสี่"
- **THEN** the system accepts it and returns an ingest result

#### Scenario: Report without a location is rejected
- **WHEN** a report arrives with an empty location
- **THEN** the system rejects it with an error that names the location field
- **AND** no incident is created or changed

### Requirement: Classify each report
The system SHALL give every report exactly one category: `fire`, `hazard`, `rescue` or `other`. Each category SHALL have a fixed map colour: fire `red`, hazard `yellow`, rescue `blue`, other `grey`.

#### Scenario: Different words for the same fire
- **WHEN** one report says "ห้องแถวไฟไหม้" and another says "ตึกแถวไฟไหม้"
- **THEN** both are classified as `fire` with colour `red`

#### Scenario: Gas leak
- **WHEN** a report says "ได้กลิ่นแก๊สแรงมาก ถังแก๊สร้านก๋วยเตี๋ยวรั่ว"
- **THEN** it is classified as `hazard` with colour `yellow`

#### Scenario: Classification still works without the language model
- **WHEN** the language model cannot be reached
- **THEN** the system still classifies the report, using Thai keywords
- **AND** the ingest result marks the classification as `fallback`

### Requirement: Extract people trapped or injured
The system SHALL record from each report how many people are trapped and how many are injured. Each count is a number, or `unknown` when the caller did not say or was unsure. The system MUST NOT turn an unsure answer into a number.

#### Scenario: Caller reports a trapped person
- **WHEN** the people answer is "มีคุณยายติดอยู่ชั้นสอง ลงมาไม่ได้"
- **THEN** trapped is 1 and the detail "ชั้นสอง" (second floor) is kept

#### Scenario: Caller is unsure
- **WHEN** the people answer is "ไม่แน่ใจครับ เห็นคนวิ่งออกมาหลายคน"
- **THEN** trapped and injured are both `unknown`

#### Scenario: Caller says nobody
- **WHEN** the people answer is "ไม่มีครับ คนออกมาหมดแล้ว"
- **THEN** trapped and injured are both 0

### Requirement: Locate each report
The system SHALL turn the spoken location into latitude and longitude in Bangkok. If no place can be found, the report SHALL still be accepted, with no coordinates and the flag `location_unconfirmed`.

#### Scenario: Known landmark
- **WHEN** the location is "แยกคลองเตย ถนนพระรามสี่"
- **THEN** the report gets coordinates within 300 m of the Khlong Toei intersection

#### Scenario: Unknown place
- **WHEN** the location cannot be matched to any place
- **THEN** the report is accepted with no coordinates and `location_unconfirmed` set

### Requirement: Attach each report to an incident
The system SHALL attach a report to an open incident that has the same category, is within 500 m, and had its latest report within the last 30 minutes. When more than one incident qualifies, it SHALL pick the nearest. Otherwise it SHALL open a new incident. A report without coordinates SHALL always open a new incident.

#### Scenario: Two callers, one fire
- **WHEN** สมชาย reports a fire opposite Khlong Toei Market and, a minute later, มาลี reports a fire at the Khlong Toei intersection
- **THEN** both reports belong to the same incident and it has 2 callers

#### Scenario: Different category nearby
- **WHEN** a hazard report comes in 100 m from an open fire incident
- **THEN** it opens a new incident

#### Scenario: Same category far away
- **WHEN** a fire report comes in at Chatuchak while a fire incident is open at Khlong Toei
- **THEN** it opens a new incident

#### Scenario: Too late to merge
- **WHEN** a fire report comes in 200 m from a fire incident whose latest report was 45 minutes ago
- **THEN** it opens a new incident

### Requirement: Tell the agent whether the incident is new
The ingest result SHALL say whether the report opened a new incident or joined an existing one, and SHALL give the incident id and caller count. It SHALL be returned in under 5 seconds, so the agent can choose its closing line while the caller is still on the line.

#### Scenario: Second caller hears it is already reported
- **WHEN** มาลี's report joins the incident opened by สมชาย
- **THEN** the ingest result says `joined`, with caller count 2

### Requirement: Combine facts across callers
An incident SHALL show: category, colour, location (from its first located report), caller count, call ids, first and latest report times, trapped and injured counts, and severity. The counts SHALL be the highest number any caller gave, or `unknown` if no caller gave a number. Severity SHALL be `high` when anyone is trapped or injured, and `medium` otherwise.

#### Scenario: Second caller raises severity
- **WHEN** สมชาย is unsure about people and มาลี reports one person trapped
- **THEN** the incident has trapped 1 and severity `high`

#### Scenario: No numbers given
- **WHEN** every caller of an incident was unsure about people
- **THEN** trapped and injured stay `unknown` and severity is `medium`

### Requirement: Provide the incident list as JSON
The system SHALL provide all incidents as a JSON list, newest first, with the fields from "Combine facts across callers" plus each caller's name and location as spoken. The list SHALL reflect a report as soon as it is ingested.

#### Scenario: Demo calls on the dashboard
- **WHEN** the three demo calls (สมชาย, มาลี, นิรันดร์) have been ingested
- **THEN** the list has 2 incidents: a red fire at Khlong Toei with 2 callers and severity `high`, and a yellow hazard at Chatuchak with 1 caller and severity `medium`
