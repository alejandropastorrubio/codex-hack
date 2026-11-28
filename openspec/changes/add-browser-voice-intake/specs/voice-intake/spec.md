# Spec Delta

## Purpose

Lets a person report an emergency by talking to an AI agent that answers like a Bangkok emergency line operator, and shows the conversation as a live transcript.

## ADDED Requirements

### Requirement: Caller starts a call from the browser
The system SHALL let a caller start a two-way voice call with the emergency agent from a web page, using the device microphone and speakers.

#### Scenario: Call connects and agent greets first
- **WHEN** the caller opens the call page, presses Call and allows microphone access
- **THEN** the call connects and the agent speaks first with "Bangkok emergency line, what is your emergency?"

#### Scenario: Microphone access denied
- **WHEN** the caller presses Call and denies microphone access
- **THEN** no call is started and the page tells the caller that the microphone is needed

### Requirement: Call setup failure is reported
The system SHALL show the caller an error and return the page to its idle state when the call cannot be set up.

#### Scenario: Server cannot create the call
- **WHEN** the caller presses Call and the voice service rejects or fails the call setup
- **THEN** the page shows that the call could not connect and the Call button is available again

### Requirement: API key stays on the server
The system MUST NOT send the OpenAI API key, or any credential that grants general API access, to the browser.

#### Scenario: Browser traffic carries no API key
- **WHEN** a call is set up and held from the call page
- **THEN** no page, script or response delivered to the browser contains the OpenAI API key

### Requirement: Agent collects the emergency report
The agent SHALL speak English, ask one short question at a time, and find out what happened, the exact location and whether anyone is hurt. It SHALL NOT ask for a callback number.

#### Scenario: Caller reports a fire
- **WHEN** the caller says there is a fire in a building
- **THEN** the agent asks for the location and injuries it does not have yet, one at a time

#### Scenario: Vague location
- **WHEN** the caller gives a location without a street, soi, BTS or MRT station, or landmark
- **THEN** the agent asks for one of those before moving on

### Requirement: Agent reads the report back once
The agent SHALL NOT repeat the caller's answers or ask the caller to confirm them while it collects the report. It SHALL read back what happened and the location once, in one sentence, when it has what happened, the location and injuries.

#### Scenario: No repetition between questions
- **WHEN** the caller gives the location
- **THEN** the agent asks the next missing question without repeating the location or asking whether it is right

#### Scenario: Single read-back
- **WHEN** the agent has what happened, the location and injuries
- **THEN** the agent reads back what happened and the location in one sentence, and does not read them back again later in the call

### Requirement: Caller can interrupt the agent
The system SHALL stop the agent's speech when the caller starts talking.

#### Scenario: Caller talks over the agent
- **WHEN** the caller starts speaking while the agent is talking
- **THEN** the agent stops speaking and responds to what the caller said

### Requirement: Live transcript of the call
The call page SHALL show the conversation as text while the call is in progress, each line labelled as caller or agent, in the order the turns happened.

#### Scenario: Turns appear in order
- **WHEN** the agent greets, the caller answers and the agent asks a follow-up question
- **THEN** the page shows an agent line, then a caller line, then an agent line, in that order

#### Scenario: Agent line appears as it speaks
- **WHEN** the agent is speaking
- **THEN** the agent's line on the page fills in while the audio plays, not only after the agent finishes

### Requirement: Caller ends the call
The system SHALL end the call, stop using the microphone and keep the transcript on screen when the caller presses Hang up.

#### Scenario: Hang up
- **WHEN** the caller presses Hang up during a call
- **THEN** the agent's audio stops, the microphone is released and the transcript stays visible
