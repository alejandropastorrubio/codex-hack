# Spec Delta

## Purpose

Gives a dispatcher, and the demo audience, one live view of who is on duty, which incidents are open, which agencies are on each one, and what was said.

## ADDED Requirements

### Requirement: Dashboard shows incidents live
The dashboard SHALL list incidents newest first and show a new incident within 2 seconds of its creation, without reloading the page. Each incident SHALL show its type, location, summary, injuries, number of reports and time of the first report.

#### Scenario: New incident appears
- **WHEN** the dashboard is open and an incident is created
- **THEN** the incident appears at the top of the list within 2 seconds

#### Scenario: Linked report
- **WHEN** a second report is linked to an incident
- **THEN** that incident shows two reports and its updated summary, without moving or duplicating

### Requirement: Dashboard shows each agency's status
Each incident SHALL show one status line per dispatched agency: ringing, in briefing, accepted, declined, handed over, unanswered or no unit available. Accepted lines SHALL show the responder's name and arrival time. Declined lines SHALL show the reason. Handed-over lines SHALL show the responder's name and the agency they passed it to. Escalated agencies SHALL show who requested them.

#### Scenario: Escalation from police to the rescue center
- **WHEN** police answers, requests the rescue center, and it accepts with an arrival time of 5 minutes
- **THEN** the incident shows a police line in briefing or accepted, and a rescue center line "requested by Somchai" moving from ringing to in briefing to accepted, "5 min"

### Requirement: Dashboard shows the conversations
Each incident SHALL show every caller conversation and every briefing conversation as transcripts that update while the calls are in progress.

#### Scenario: Live transcript
- **WHEN** the police responder asks a question during the briefing
- **THEN** the question and the agent's answer appear under that incident's police briefing transcript

### Requirement: Dashboard shows responders on duty
The dashboard SHALL list on-duty responders grouped by agency, and update the list when responders go on or off duty.

#### Scenario: Responder joins
- **WHEN** a responder goes on duty for the rescue center
- **THEN** their name appears under the rescue center on the dashboard without a reload

### Requirement: Dashboard opened late shows current state
A dashboard opened after incidents exist SHALL show every incident in its current state, with its transcripts so far, and the current on-duty list.

#### Scenario: Reload mid-demo
- **WHEN** the dashboard page is reloaded while police is in briefing
- **THEN** it shows the incident with police in briefing and all transcripts so far
