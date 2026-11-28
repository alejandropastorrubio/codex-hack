# Spec Delta

## Purpose

Turns emergency calls into structured incidents routed to the right agency, merges repeat reports of the same incident, and keeps callers informed while they stay on the line.

## ADDED Requirements

### Requirement: Agent creates an incident during the call
The intake agent SHALL create an incident once it knows what happened, where, and whether anyone is hurt. The incident SHALL hold the incident type, location, a one-sentence summary, injuries, and the time of each report. When the caller who created the incident corrects the location, the system SHALL update it and SHALL tell any responder being briefed.

#### Scenario: Flood reported with full details
- **WHEN** the caller reports the road at Asok junction flooded knee-high, with cars stalling and nobody hurt
- **THEN** an incident is created with type flood, the Asok junction location and no injuries

#### Scenario: Caller corrects the location after the read-back
- **WHEN** the agent reads back "Asok junction" and the caller who reported it says it is Asok Montri Road at soi 21
- **THEN** the incident's location becomes Asok Montri Road at soi 21, no new incident is created, and a responder in a briefing hears the corrected location

#### Scenario: Details still missing
- **WHEN** the caller has said what happened but not where
- **THEN** no incident is created yet and the agent asks for the location

### Requirement: Every new incident goes to police first
The system SHALL dispatch each new incident to police (191) first, whatever the caller describes. Neither the caller nor the intake agent chooses the agency. The rescue center (199) joins only when a responder asks for it. There are two agencies: police and the rescue center.

#### Scenario: Flooded road
- **WHEN** the caller reports a flooded road with stalled cars and nobody trapped
- **THEN** the incident is dispatched to police

#### Scenario: Person trapped
- **WHEN** the first caller already reports a person trapped in a car in rising water
- **THEN** the incident is dispatched to police, and the rescue center is not rung until police asks for it

### Requirement: Repeat report is linked to the open incident
When a caller describes an incident that matches an open incident by place and kind, the agent SHALL ask the caller to confirm it is the same one. That question SHALL be the only confirmation the caller is asked. If confirmed, the system SHALL add the call as a further report on that incident, update its details, and SHALL NOT dispatch it again.

#### Scenario: Second witness of the same flood
- **WHEN** a flood incident at Asok junction is open and a second caller reports the water rising fast at Asok with an elderly woman stuck in her car
- **THEN** the agent asks whether this is the flooding already reported at Asok junction, and after the caller confirms, the incident shows two reports and its summary includes the trapped woman

#### Scenario: Different incident nearby
- **WHEN** the caller says it is not the same incident
- **THEN** a new incident is created and dispatched on its own

### Requirement: Caller is told help is being alerted
After the report is recorded, the agent SHALL tell the caller which agency is handling it and keep the call open. For a linked report, when an agency has accepted, the agent SHALL say who is on the way and the time left on the arrival time they gave, counted from when they accepted. For a new incident, this message SHALL be the agent's single read-back of what happened and the location.

#### Scenario: Responders on duty
- **WHEN** a new incident is created and at least one responder of its agency is on duty
- **THEN** the agent says, in one or two sentences, what happened and where, that the agency is being alerted, and asks the caller to stay on the line

#### Scenario: Linked report
- **WHEN** a report is linked to an incident whose agencies are ringing or in a briefing
- **THEN** the agent tells the caller that help is already being arranged and that their details were passed on, without reading the location back again

#### Scenario: Linked report while a unit is on the way
- **WHEN** the rescue center accepted the Asok junction flood with 5 minutes two minutes ago, and a second caller confirms they are calling about it
- **THEN** no agency is rung, and the agent tells the caller the rescue center responder is already on the way and should arrive in about 3 minutes, without reading the location back

#### Scenario: No responder on duty
- **WHEN** a new incident is created and no responder of its agency is on duty
- **THEN** that agency's status is no unit available and the agent tells the caller that a dispatcher will follow up

### Requirement: Caller transcripts are kept with the incident
The system SHALL store each report's conversation on the incident, as lines labelled caller or agent in the order the turns happened, including lines spoken after the report was recorded.

#### Scenario: Two reports
- **WHEN** two callers have reported the same incident
- **THEN** the incident holds two separate transcripts, each in its own order

### Requirement: Callers hear responders' answers
While a caller of an incident is still connected, the agent on that call SHALL tell them each responder decision as soon as it is recorded.

#### Scenario: Responder accepts
- **WHEN** a rescue center responder accepts with an arrival time of 5 minutes and caller two is still on the line
- **THEN** the agent tells caller two that the rescue center accepted and is about 5 minutes away

#### Scenario: Responder declines or does not answer
- **WHEN** a responder declines or nobody answers the ring
- **THEN** the agent tells connected callers that a dispatcher is arranging another unit

#### Scenario: Caller already hung up
- **WHEN** a decision is recorded after every caller of the incident hung up
- **THEN** the decision is stored on the incident and nothing is sent to any caller
