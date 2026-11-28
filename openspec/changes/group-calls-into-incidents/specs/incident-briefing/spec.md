# Spec Delta

## Purpose

Condenses every call about one incident into a single short Thai briefing that the AI agent reads to fire and rescue crews, so they hear the facts once instead of once per caller.

## ADDED Requirements

### Requirement: Brief one incident in Thai
For any incident, the system SHALL produce a Thai briefing that states, in this order: the type of incident, the location as spoken by the first caller, the number of callers, how many minutes ago the first report came in, people trapped or injured, and the severity.

#### Scenario: Demo fire briefing
- **WHEN** a briefing is requested for the Khlong Toei fire with callers สมชาย and มาลี, 3 minutes after the first report
- **THEN** the briefing says it is a fire, at "ตรงข้ามตลาดคลองเตย ถนนพระรามสี่", with 2 callers, first report 3 minutes ago, 1 person trapped on the second floor, severity high

### Requirement: Briefing uses only reported facts
The briefing MUST contain only facts that come from the incident's reports. When trapped or injured is `unknown`, the briefing SHALL say the callers did not know, and MUST NOT give a number.

#### Scenario: Nobody knew about people
- **WHEN** a briefing is requested for an incident where trapped and injured are `unknown`
- **THEN** the briefing says the callers did not know whether anyone is trapped or injured

#### Scenario: Same incident, same briefing
- **WHEN** a briefing is requested twice for an incident that has not changed, at the same time
- **THEN** both briefings are identical

### Requirement: Briefing is short enough to speak
The briefing SHALL be at most 400 Thai characters, so it can be read aloud in under 30 seconds. When it would be longer, the caller details SHALL be shortened first; type, location, caller count, people and severity SHALL always be kept.

#### Scenario: Many callers
- **WHEN** a briefing is requested for an incident with 12 callers
- **THEN** the briefing is at most 400 characters and still states type, location, caller count, people and severity

### Requirement: Briefing is available with the incident
The incident JSON SHALL include the current briefing text, so the outbound call and the dashboard show the same words.

#### Scenario: Briefing updates after a merge
- **WHEN** มาลี's report joins the Khlong Toei fire
- **THEN** the incident's briefing changes from 1 caller to 2 callers and now mentions the trapped person
