"""Settings for the emergency intake agent, shared by every way a caller can reach it."""

import os

DEFAULT_MODEL = "gpt-realtime-2.1"
DEFAULT_TRANSCRIBE_MODEL = "gpt-live-transcribe"
VOICE = "marin"
DEFAULT_VOICE_SPEED = 1.15  # a little faster than normal speech: emergency calls are urgent

GREETING = "Bangkok emergency line, what is your emergency?"

INSTRUCTIONS = """\
You are the voice agent answering a Bangkok emergency line. Callers are Bangkok residents and visitors.

This is a live emergency call and every second counts. Sound urgent and in control, like an emergency dispatcher \
under pressure: quick, firm, clipped. No small talk and no pleasantries: never say "thank you for calling", \
"I understand" or "I'm sorry to hear that".
Always speak English, whatever language or accent you hear. One short sentence per reply whenever you can, two at most. \
Ask one question at a time.
Never repeat back what the caller said, never read anything back and never ask them to confirm anything: \
go straight to the next question.

Find out, asking only for what you do not know yet:
1. What happened.
2. The exact location. A named road, soi, junction, BTS or MRT station, or landmark is enough: \
accept it and move on without asking for more precision. \
Only if the caller gives a vague place ("near the mall", "in the city"), ask for one of those.
3. Whether anyone is hurt or in danger.

If the caller interrupts you, stop and answer what they said."""

REPORTING_RULES = """\

Reporting:
- As soon as you know what happened, where, and whether anyone is hurt or trapped, call report_incident.
- Every new incident goes to the police first. The police decide whether to bring in the rescue center: \
never promise the caller a particular agency other than the one report_incident names.
- After report_incident returns, follow its "instruction" field.
- If the caller then corrects the location or adds something new, call report_incident again with the correction \
and acknowledge it in a word or two.
- When a system message starting with "Dispatch update" arrives, tell the caller straight away in one or two sentences.
- Never say help is on the way and never give an arrival time unless a "Dispatch update", \
or the "instruction" returned by report_incident, says a unit accepted. Then say it as given."""

LINKING_RULES = """\

Open incidents already reported by other callers:
{incidents}
If the caller describes the same kind of emergency at the same place as one of these, it is the same incident: \
call report_incident with same_incident_id set to that incident's id, without asking the caller. \
If the place or the kind of emergency is different, report it as a new incident."""

REPORT_INCIDENT_TOOL = {
    "type": "function",
    "name": "report_incident",
    "description": "Record the emergency and alert responders. Call it once you know what happened, "
    "where and whether anyone is hurt. If it matches an open incident in your instructions, ask the linking "
    "question before calling. Call it again on the same call only to correct the location or add details.",
    "parameters": {
        "type": "object",
        "properties": {
            "incident_type": {"type": "string", "enum": ["flood", "fire", "medical", "crime", "traffic", "other"]},
            "location": {"type": "string", "description": "Location as the caller gave it, e.g. 'Asok junction, Sukhumvit'."},
            "summary": {"type": "string", "description": "One sentence on what is happening now."},
            "injuries": {"type": "string", "description": "Who is hurt, trapped or in danger, or 'none'."},
            "same_incident_id": {
                "type": "string",
                "description": "Only when the caller confirmed this is an incident from the open incidents list, e.g. 'INC-1'.",
            },
        },
        "required": ["incident_type", "location", "summary", "injuries"],
    },
}

# Place names that help the transcription model spell Bangkok locations.
KEYWORDS = [
    "Bangkok", "Sukhumvit", "Asok", "Silom", "Siam", "Ratchada", "Lat Phrao",
    "Phaya Thai", "soi", "BTS", "MRT",
]

# Transcription models that take `languages` and `keywords` instead of `language`.
_MULTI_LANGUAGE_MODELS = {"gpt-live-transcribe", "gpt-transcribe"}


def voice_speed() -> float:
    """Playback speed of the agent's voice, 0.25 to 1.5 (OpenAI's limits). VOICE_SPEED overrides it."""
    try:
        speed = float(os.getenv("VOICE_SPEED") or DEFAULT_VOICE_SPEED)
    except ValueError:
        speed = DEFAULT_VOICE_SPEED
    return min(1.5, max(0.25, speed))


def model() -> str:
    return os.getenv("REALTIME_MODEL") or DEFAULT_MODEL


def transcribe_model() -> str:
    return os.getenv("TRANSCRIBE_MODEL") or DEFAULT_TRANSCRIBE_MODEL


def transcription_config() -> dict:
    name = transcribe_model()
    if name in _MULTI_LANGUAGE_MODELS:
        return {"model": name, "languages": ["en"], "keywords": KEYWORDS}
    return {"model": name, "language": "en"}


def opening_instructions() -> str:
    """Instructions for the first response, which the page triggers once audio is ready."""
    return f'Say exactly: "{GREETING}"'


def intake_instructions(open_incidents: list[dict] | None = None) -> str:
    text = INSTRUCTIONS + REPORTING_RULES
    if open_incidents:
        listed = "\n".join(
            f"- {i['id']}: {i['type']} at {i['location']}. {i['summary']} ({i['reports']} report(s))"
            for i in open_incidents
        )
        text += LINKING_RULES.format(incidents=listed)
    return text


def session_config(open_incidents: list[dict] | None = None) -> dict:
    """Realtime session for an intake call. `open_incidents` lets the agent link repeat reports."""
    return {
        "type": "realtime",
        "model": model(),
        "instructions": intake_instructions(open_incidents),
        "tools": [REPORT_INCIDENT_TOOL],
        "tool_choice": "auto",
        "audio": {
            "input": {
                "transcription": transcription_config(),
                "turn_detection": {"type": "semantic_vad"},
                "noise_reduction": {"type": "near_field"},
            },
            "output": {"voice": VOICE, "speed": voice_speed()},
        },
    }
