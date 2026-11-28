# Spec Delta

## Purpose

Gives police command officers one live view of where flood calls concentrate, who called, what they said, and what each agency has done.

## ADDED Requirements

### Requirement: Calls appear on a gridded map as they arrive
The command page SHALL place each call with a known location on a map of Bangkok divided into lettered and numbered squares, and SHALL shade each square by the number of calls in the selected time window. A new call SHALL appear on the map and at the top of the queue within 2 seconds, without a reload.

#### Scenario: Second Asok call
- **WHEN** a second call about Asok junction arrives
- **THEN** its pin appears in square E9, the square's count rises by one, and the call is first in the queue

#### Scenario: Unknown location
- **WHEN** a live call's location does not match a known landmark
- **THEN** the call appears in the queue marked "location not matched to the map" and no point is drawn

### Requirement: Each call shows who called and what they said
Each call SHALL show the caller's name, a masked callback number, the time, the grid reference, the AI summary, and its transcript. When a clip exists, the page SHALL play it and highlight the transcript line being spoken.

#### Scenario: Play a clip
- **WHEN** the officer plays a call's clip
- **THEN** the waveform shows progress and the line being spoken is highlighted; clicking a line plays from that line

### Requirement: AI output and the feed are labelled
Facts extracted by AI SHALL be labelled as AI output to check against the clip. Unknown values SHALL be shown as unknown. The top bar SHALL say whether the page shows the replay or live calls. The page SHALL NOT carry a "Simulation" label (team decision, 28 Nov 2026); the README and the pitch say it is a simulation.

#### Scenario: Unknown injuries
- **WHEN** a caller did not say whether anyone is hurt
- **THEN** Injuries shows "Unknown", not "None"

### Requirement: Agency lines are shown as recorded
The page SHALL show, for the selected call's incident, one line per agency with its recorded status, responder, the responder's arrival estimate, decline reason and who requested it. It SHALL never show a status the server did not record, and never "rescued".

#### Scenario: Fire accepts
- **WHEN** fire accepts with 5 minutes after police requested a boat
- **THEN** the fire line shows Accepted, the responder's name, "arriving in about 5 min (responder's estimate)" and "requested by" the police officer with the reason

### Requirement: Calls are labelled while the caller speaks
Each call on the desk SHALL show labels derived from the caller's own words, added as the transcript grows: the kind of call (person trapped, flood report, injured), where the caller is (inside, on the street), vulnerable people, water level and whether it is rising, hazards, and confirmation that it is the same incident.

#### Scenario: Second caller reports someone trapped
- **WHEN** Malee says the water is rising fast at Asok junction, an elderly woman is stuck in her car and she does not know if she is hurt
- **THEN** the call shows "Person trapped", "Elderly woman in a car", "Injuries unknown" and "Water rising fast", is marked critical, and injuries are not shown as present

### Requirement: Situation panel distils the desk's calls
The page SHALL show, for the most severe incident on the desk, a headline, the place, at most four key points (people, water, callers, hazards), the response steps with their recorded times, what is not known yet, and a draft public message that is marked as a draft until the officer approves it.

#### Scenario: Two callers, one incident
- **WHEN** Somsri reports knee-high water and stalled cars at Asok junction with nobody hurt, and Malee then confirms the same incident
- **THEN** the panel headline names the trapped person, the key points read "2 callers, same incident · Somsri and Malee", and the response steps end with "Rescue center on the way · about 5 min (their estimate)" once the rescue center accepts

### Requirement: City context uses the last hour
The city strip, the map shading and the busiest squares SHALL all count calls from the last 60 minutes.

#### Scenario: Old call drops out
- **WHEN** a call becomes older than 60 minutes
- **THEN** it no longer counts in the strip, the square shading or the busiest squares
