# Spec Delta

## Purpose

Lets FloodLink's agents work in Thai as well as English, because the product serves Thailand, while keeping English as the default so the live demo stays predictable.

## ADDED Requirements

### Requirement: Three language modes
The system SHALL support the language modes `en`, `th` and `both` for the intake agent and the briefing agent. The mode SHALL come from the page's `lang` parameter when it is valid, otherwise from `FLOODLINK_LANGUAGE`, otherwise `en`. An invalid value SHALL be ignored with a logged warning.

#### Scenario: Default
- **WHEN** neither the page nor `FLOODLINK_LANGUAGE` sets a language
- **THEN** both agents speak English, exactly as specified in `add-browser-voice-intake` and `add-officer-dispatch`

#### Scenario: Page override
- **WHEN** `FLOODLINK_LANGUAGE` is `th` and the caller page is opened with `?lang=both`
- **THEN** that call uses `both`

#### Scenario: Invalid value
- **WHEN** `FLOODLINK_LANGUAGE` is `fr`
- **THEN** English is used and a warning is logged

### Requirement: Thai intake
In `th` mode the intake agent SHALL greet in Thai, speak Thai in a polite call-taker register, transcribe Thai, recognise Bangkok place names in Thai script, and read the location back in Thai. In `both` mode it SHALL greet in both languages and answer in whichever language the caller speaks, switching when they switch.

#### Scenario: Thai caller
- **WHEN** a call starts in `th` mode
- **THEN** the agent greets "สายด่วนเหตุฉุกเฉินกรุงเทพฯ ค่ะ เกิดเหตุอะไรคะ" and transcription is set to Thai with Thai place names such as "อโศก"

#### Scenario: Caller switches language
- **WHEN** a call in `both` mode starts in English and the caller answers in Thai
- **THEN** the agent continues in Thai

### Requirement: Thai briefing
In `th` mode the briefing agent SHALL brief and answer in Thai, and SHALL say "ไม่มีข้อมูลส่วนนั้นค่ะ" when the answer is not in its facts. In `both` mode it SHALL start in English and continue in Thai if the responder speaks Thai.

#### Scenario: Question it cannot answer
- **WHEN** a Thai-mode responder asks something the facts do not cover
- **THEN** the agent says "ไม่มีข้อมูลส่วนนั้นค่ะ" and invents nothing

### Requirement: Incident data stays readable by everyone
In every mode, the incident type, summary and injuries SHALL be written in English. A location said in Thai SHALL keep the caller's words and add the English name, for example "แยกอโศก (Asok junction)". Caller and briefing transcripts SHALL keep the language that was spoken.

#### Scenario: Thai report
- **WHEN** a Thai caller reports flooding at แยกอโศก
- **THEN** the incident summary is in English and the location reads "แยกอโศก (Asok junction)"

### Requirement: Thai text survives the call setup
Opening instructions that contain Thai SHALL reach the browser intact, even though HTTP headers carry only Latin-1.

#### Scenario: Thai greeting header
- **WHEN** a call is set up in `th` mode
- **THEN** the opening-instructions header is ASCII-safe, and the page decodes it to the Thai greeting
