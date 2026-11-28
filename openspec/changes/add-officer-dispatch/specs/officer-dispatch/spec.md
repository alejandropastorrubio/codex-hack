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
Answering SHALL start a two-way voice conversation with a briefing agent that speaks first and states the incident type, location, injuries, and, for an escalation, who requested it and why. The opening SHALL end by asking whether the responder accepts and how many minutes until they arrive. For police, when the facts show someone trapped, hurt or in danger, or a fire, the opening SHALL instead recommend the rescue center and ask whether police takes it or passes it on; the decision stays with police.

#### Scenario: Police briefing
- **WHEN** the police responder answers the Asok junction flood incident with two reports
- **THEN** the agent says, without being asked, that Asok junction is flooded, an elderly woman is stuck in her car, and two callers reported it

#### Scenario: Police briefing recommends the rescue center
- **WHEN** the police responder answers an incident where a caller reported a person trapped, hurt or in danger, or a fire
- **THEN** the agent's opening ends by asking whether police takes it or the agent should pass it to the rescue center, and the agent rings the rescue center only if police chooses that

#### Scenario: Escalation briefing
- **WHEN** the rescue center responder answers a dispatch requested by police responder Somchai
- **THEN** the agent's opening includes that Somchai of police requested the rescue center and the reason Somchai gave

### Requirement: Briefing agent is urgent and never repeats
The briefing agent SHALL speak in short, urgent sentences, SHALL NOT repeat the responder's words back, and SHALL NOT ask them to confirm what they said.

#### Scenario: Responder gives an arrival time
- **WHEN** the responder says "We're going, five minutes"
- **THEN** the agent records it and ends the call in a few words, without saying the five minutes back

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
The briefing agent SHALL ask the responder to accept or decline. An acceptance SHALL record an arrival time in minutes. A decline SHALL record the reason if given. Saying they are going counts as accepting. After recording, the agent SHALL acknowledge in a few words and end the call, without repeating the decision or the arrival time.

#### Scenario: Accept with arrival time
- **WHEN** the rescue center responder says "We'll bring a boat, five minutes"
- **THEN** the rescue center assignment is accepted, with the responder's name and an arrival time of 5 minutes, and the agent does not ask whether they accept

#### Scenario: Decline
- **WHEN** a responder says they cannot take it because they are on another call
- **THEN** their agency's assignment is declined, with that reason

#### Scenario: Hang-up before deciding
- **WHEN** a responder ends the briefing call before accepting or declining, and did not request another agency
- **THEN** their agency's assignment goes back to ringing, so a responder of that agency can answer again

### Requirement: Responder can request another agency
When a responder asks for another agency during a briefing, the briefing agent SHALL request it straight away, without asking the responder to confirm, and SHALL tell the responder which agency it alerted. The system SHALL dispatch that agency to the same incident with the responder's name and reason. Unless they hand it over, the requesting responder's own assignment SHALL stay as it is. An agency already dispatched to the incident SHALL NOT be dispatched again.

#### Scenario: Police asks for the rescue center
- **WHEN** the police responder says "she's trapped, we need a rescue boat, call the rescue center"
- **THEN** on-duty rescue center responders are rung for the same incident, and the agent tells the police responder it alerted the rescue center without first asking them to confirm

#### Scenario: Agency already dispatched
- **WHEN** a responder asks for the rescue center and it is already dispatched to the incident
- **THEN** no new ring starts and the agent tells the responder the rescue center is already on it, with its current status

### Requirement: Responder can hand the incident over
When a responder hands the incident to another agency instead of taking it, the system SHALL dispatch that agency and mark the responder's assignment handed over to it. A handed-over assignment SHALL NOT ring again and SHALL NOT be recorded as declined. A responder who requests another agency and ends the call without deciding SHALL be treated as handing over.

#### Scenario: Police hands the incident to the rescue center
- **WHEN** the police responder says "this needs the rescue center, pass it to them"
- **THEN** on-duty rescue center responders are rung, the police assignment shows handed over to the rescue center, the agent says goodbye, and police is not rung again when the call ends
- **AND** the rescue center briefing opens with the police responder's name and that police passed the incident to them

#### Scenario: Hang-up after requesting another agency
- **WHEN** a responder requests another agency and ends the briefing call without accepting or declining
- **THEN** their agency's assignment is handed over to that agency and does not ring again

### Requirement: API key stays on the server for responders
The system MUST NOT send the OpenAI API key, or any credential that grants general API access, to the officer page.

#### Scenario: Officer traffic carries no API key
- **WHEN** a responder goes on duty, is rung and holds a briefing call
- **THEN** no page, script, event or response delivered to their browser contains the OpenAI API key
