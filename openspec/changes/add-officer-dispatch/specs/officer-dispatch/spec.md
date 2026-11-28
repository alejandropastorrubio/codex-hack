# Spec Delta

## Purpose

Lets responders receive incidents on their phones, talk them through with a briefing agent, accept or decline, and pull in another agency, so dispatch does not wait for a human call-taker.

## ADDED Requirements

### Requirement: Responder goes on duty
The officer page SHALL let a responder enter a name, choose one agency (police or rescue center) and go on duty. The responder SHALL count as on duty while the page stays connected, and as off duty once it disconnects.

#### Scenario: Going on duty
- **WHEN** a responder enters "Somchai", chooses police and presses Go on duty
- **THEN** the page shows them on duty for police and the dashboard lists Somchai under police

#### Scenario: Closing the page
- **WHEN** an on-duty responder closes the officer page
- **THEN** they are no longer listed as on duty and are not rung for new incidents

### Requirement: Matching responders are rung
When an agency is dispatched to an incident, the system SHALL ring every on-duty responder of that agency and no responder of another agency. A ringing page SHALL play a ring sound and show the incident type, location, summary and number of reports, updating them if a new report arrives while it rings.

#### Scenario: Police dispatch with mixed responders on duty
- **WHEN** police is dispatched while one police and one rescue center responder are on duty
- **THEN** only the police responder's page rings, showing the incident details

#### Scenario: New report while ringing
- **WHEN** a second report is linked to the incident while the police page is ringing
- **THEN** the ringing page shows two reports and the updated summary

### Requirement: First responder to answer takes the agency's assignment
For each agency dispatched to an incident, the first of its responders to answer SHALL take that assignment. Every other ringing page of that agency for that incident SHALL stop ringing and show that it was taken.

#### Scenario: Two responders rung
- **WHEN** two rescue center responders are rung for the same incident and one answers
- **THEN** the other page stops ringing and shows the incident as taken, and its Answer button no longer connects

### Requirement: Unanswered ring times out
If no responder of a dispatched agency answers within 90 seconds, the system SHALL stop that agency's ringing and mark its assignment unanswered.

#### Scenario: Nobody answers
- **WHEN** a rescue center dispatch rings for 90 seconds without an answer
- **THEN** all rescue center pages for that incident stop ringing and the rescue center assignment is unanswered

### Requirement: Responder is briefed by voice
Answering SHALL start a two-way voice conversation with a briefing agent that speaks first and states the incident type, location, injuries, and, for an escalation, who requested it and why.

#### Scenario: Police briefing
- **WHEN** the police responder answers the Asok junction flood incident with two reports
- **THEN** the agent says, without being asked, that Asok junction is flooded, an elderly woman is stuck in her car, and two callers reported it

#### Scenario: Escalation briefing
- **WHEN** the rescue center responder answers a dispatch requested by police responder Somchai
- **THEN** the agent's opening includes that Somchai of police requested the rescue center and the reason Somchai gave

### Requirement: Briefing agent answers only from known facts
The briefing agent SHALL answer the responder's questions using only the incident, its reports' transcripts and any escalation request, and SHALL say it does not know when the answer is not there.

#### Scenario: Question covered by a caller
- **WHEN** the responder asks how deep the water is and caller one said knee-high
- **THEN** the agent answers knee-high, according to the first caller

#### Scenario: Question not covered
- **WHEN** the responder asks something no caller mentioned
- **THEN** the agent says it does not have that information

### Requirement: Briefing agent hears about new reports
When a report is linked to an incident during a briefing, the briefing agent SHALL tell the responder what is new.

#### Scenario: Report arrives mid-briefing
- **WHEN** a caller adds that the water has reached the car windows while the police responder is being briefed
- **THEN** the briefing agent tells the police responder that a new report says the water has reached the car windows

### Requirement: Responder's decision is recorded
The briefing agent SHALL ask the responder to accept or decline. An acceptance SHALL record an arrival time in minutes. A decline SHALL record the reason if given.

#### Scenario: Accept with arrival time
- **WHEN** the rescue center responder says "We'll bring a boat, five minutes"
- **THEN** the rescue center assignment is accepted, with the responder's name and an arrival time of 5 minutes

#### Scenario: Decline
- **WHEN** a responder says they cannot take it because they are on another call
- **THEN** their agency's assignment is declined, with that reason

#### Scenario: Hang-up before deciding
- **WHEN** a responder ends the briefing call before accepting or declining
- **THEN** their agency's assignment goes back to ringing, so a responder of that agency can answer again

### Requirement: Responder can request another agency
When a responder asks for another agency during a briefing, the briefing agent SHALL confirm the agency, and the system SHALL dispatch that agency to the same incident with the responder's name and reason. The requesting responder's own assignment SHALL stay as it is. An agency already dispatched to the incident SHALL NOT be dispatched again.

#### Scenario: Police asks for the rescue center
- **WHEN** the police responder says "she's trapped, we need a rescue boat, call the rescue center"
- **THEN** the agent confirms it is calling the rescue center, and on-duty rescue center responders are rung for the same incident

#### Scenario: Agency already dispatched
- **WHEN** a responder asks for the rescue center and it is already dispatched to the incident
- **THEN** no new ring starts and the agent tells the responder the rescue center is already on it, with its current status

### Requirement: API key stays on the server for responders
The system MUST NOT send the OpenAI API key, or any credential that grants general API access, to the officer page.

#### Scenario: Officer traffic carries no API key
- **WHEN** a responder goes on duty, is rung and holds a briefing call
- **THEN** no page, script, event or response delivered to their browser contains the OpenAI API key
