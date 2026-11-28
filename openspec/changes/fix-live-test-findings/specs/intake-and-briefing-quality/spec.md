# Spec Delta

## Purpose

Makes sure every caller's facts and name reach the responder, a second agency joins only after an explicit yes, and transcription and rings behave well on stage. It is based on a live test of the Asok flow.

## ADDED Requirements

### Requirement: Every caller's report survives linking
Each report SHALL keep its own caller name, summary and "hurt, trapped or in danger" as that caller gave them. The briefing facts SHALL list them per caller. The incident's own summary MAY be replaced by a newer report, but no caller's report SHALL be lost.

#### Scenario: Depth from the first caller
- **WHEN** caller one reports "Road flooded knee-high" and caller two's linked report says "Water rising fast, an elderly woman is stuck in her car"
- **THEN** the police briefing facts contain both, including "knee-high"

#### Scenario: Callback-only update
- **WHEN** the same caller reports again only to add a callback number
- **THEN** that caller's report keeps its summary and the number is added

### Requirement: The caller's name is asked and kept
The intake agent SHALL ask for the caller's name together with the callback number. When given, the name SHALL be stored on that caller's report and shown with their facts in the briefing.

#### Scenario: Two named callers
- **WHEN** Somsri and then Malee report the same incident and give their names
- **THEN** the reports carry "Somsri" and "Malee", and the briefing lists "Caller 1 (Somsri)" and "Caller 2 (Malee)"

### Requirement: Escalation only after a confirmed yes
The briefing agent SHALL ask the responder to confirm the agency and the reason, and SHALL call `request_agency` only after the responder says yes.

#### Scenario: Responder asks for a boat
- **WHEN** police says "We need the rescue center with a boat"
- **THEN** the agent asks "To confirm: you want the rescue center, for a boat?" before calling `request_agency`, and does not call it if the answer is no

### Requirement: No narrated filler
Neither agent SHALL describe what it is about to do or say that it is thinking. It SHALL go straight to the next question or answer.

#### Scenario: Instructions
- **WHEN** an intake or briefing session is created in any language mode
- **THEN** its instructions forbid narrating what the agent is about to do

### Requirement: Short transcription keyword list
The transcription keyword list SHALL hold only the places the demo needs. Districts that are not used SHALL be removed, because a long list makes the model insert place names that were never said.

#### Scenario: No unused districts
- **WHEN** a session is created in `en`, `th` or `both`
- **THEN** its keywords include Asok and Sukhumvit and do not include Phaya Thai

### Requirement: Re-ring only when the card changes
A ringing officer page SHALL receive a new ring event only when something its card shows changes: type, location, summary, injuries, report count, or "requested by". New transcript lines SHALL NOT re-send the ring.

#### Scenario: Caller keeps talking while police rings
- **WHEN** five transcript lines are added to a ringing incident
- **THEN** no new ring is sent, and a newly linked report sends exactly one
