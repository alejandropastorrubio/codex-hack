# Spec Delta

## Purpose

Turns emergency calls into structured incidents routed to the right agency, merges repeat reports of the same incident, and keeps callers informed while they stay on the line.

## ADDED Requirements

### Requirement: Agent creates an incident during the call
The intake agent SHALL create an incident once it knows what happened, where, and whether anyone is hurt. The incident SHALL hold the incident type, location, a one-sentence summary, injuries, callback numbers given, and the time of each report.

#### Scenario: Flood reported with full details
- **WHEN** the caller reports the road at Asok junction flooded knee-high, with cars stalling and nobody hurt
- **THEN** an incident is created with type flood, the Asok junction location and no injuries

#### Scenario: Details still missing
- **WHEN** the caller has said what happened but not where
- **THEN** no incident is created yet and the agent asks for the location

### Requirement: Agent selects the first responding agency
The system SHALL dispatch each new incident to exactly one agency first: the rescue center (199) for anyone trapped, hurt or needing evacuation, and for fires; police (191) for crime, traffic accidents, flooding where nobody is in danger, and anything else. There are two agencies: police and the rescue center. Other agencies join only through escalation.

#### Scenario: Flooded road
- **WHEN** the caller reports a flooded road with stalled cars and nobody trapped
- **THEN** the incident is dispatched to police first

#### Scenario: Person trapped
- **WHEN** the first caller already reports a person trapped in a car in rising water
- **THEN** the incident is dispatched to the rescue center first

#### Scenario: Medical emergency
- **WHEN** the caller reports a person who collapsed and is not breathing
- **THEN** the incident is dispatched to the rescue center first

### Requirement: Repeat report is linked to the open incident
When a caller describes an incident that matches an open incident by place and kind, the agent SHALL ask the caller to confirm it is the same one. If confirmed, the system SHALL add the call as a further report on that incident, update its details, and SHALL NOT dispatch it again.

#### Scenario: Second witness of the same flood
- **WHEN** a flood incident at Asok junction is open and a second caller reports the water rising fast at Asok with an elderly woman stuck in her car
- **THEN** the agent asks whether this is the flooding already reported at Asok junction, and after the caller confirms, the incident shows two reports and its summary includes the trapped woman

#### Scenario: Different incident nearby
- **WHEN** the caller says it is not the same incident
- **THEN** a new incident is created and dispatched on its own

### Requirement: Caller is told help is being alerted
After the report is recorded, the agent SHALL tell the caller which agency is handling it and keep the call open.

#### Scenario: Responders on duty
- **WHEN** a new incident is created and at least one responder of its agency is on duty
- **THEN** the agent tells the caller that agency is being alerted and asks them to stay on the line

#### Scenario: Linked report
- **WHEN** a report is linked to an incident that responders are already handling
- **THEN** the agent tells the caller that help is already being arranged and that their details were passed on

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
