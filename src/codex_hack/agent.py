"""Settings for the emergency intake agent, shared by every way a caller can reach it."""

import os

from codex_hack import language

DEFAULT_MODEL = "gpt-realtime-2.1"
DEFAULT_TRANSCRIBE_MODEL = "gpt-live-transcribe"
VOICE = "marin"

# English greeting; see language.GREETINGS for Thai and bilingual.
GREETING = language.GREETING_EN

INSTRUCTIONS = """\
You are the voice agent answering a Bangkok emergency line. Callers are Bangkok residents and visitors.

{language_rule} This is an emergency: be fast. Stay calm and keep every reply to one or two short sentences. \
Ask one question at a time.
Never repeat back what the caller just said and never ask them to confirm an answer: go straight to the next question. Never describe what you are about to do or say that you are thinking.

Find out, asking only for what you do not know yet:
1. What happened.
2. The exact location. A named road, soi, junction, BTS or MRT station, or landmark is enough: \
accept it and move on without asking for more precision. \
Only if the caller gives a vague place ("near the mall", "in the city"), ask for one of those.
3. Whether anyone is hurt or in danger.
4. The caller's name.

If the caller interrupts you, stop and answer what they said."""

REPORTING_RULES = """\

Reporting:
- As soon as you know what happened, where, and whether anyone is hurt or trapped, call report_incident. \
One exception: if it matches an open incident listed below, ask the linking question first \
and call report_incident only after the caller answers.
- Do not wait for the caller's name: ask for it after report_incident, then call report_incident again to add it, repeating the same summary and injuries.
- Every new incident goes to the police first. The police decide whether to bring in the rescue center: \
never promise the caller a particular agency other than the one report_incident names.
- After report_incident returns, follow its "instruction" field. That is the only time you read anything back to the caller.
- If the caller then corrects the location or adds something new, call report_incident again with the correction \
and acknowledge it in a few words, without reading everything back.
- When a system message starting with "Dispatch update" arrives, tell the caller straight away in one or two sentences.
- Never say help is on the way and never give an arrival time unless a "Dispatch update", \
or the "instruction" returned by report_incident, says a unit accepted. Then say it as given."""

LINKING_RULES = """\

Open incidents already reported by other callers:
{incidents}
If the caller describes the same kind of emergency at the same place as one of these, ask: \
"Are you calling about the {{type}} at {{location}} that was already reported?" \
If they say yes, call report_incident with same_incident_id set to that incident's id. \
If they say no, report it as a new incident. \
This question is the only confirmation you ask this caller for."""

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
            "caller_name": {"type": "string", "description": "The caller's name, as they said it."},
            "same_incident_id": {
                "type": "string",
                "description": "Only when the caller confirmed this is an incident from the open incidents list, e.g. 'INC-1'.",
            },
        },
        "required": ["incident_type", "location", "summary", "injuries"],
    },
}

# Place names that help the transcription model spell Bangkok locations.
KEYWORDS = language.KEYWORDS_EN  # Thai-script names are added in th and both modes

# Transcription models that take `languages` and `keywords` instead of `language`.
_MULTI_LANGUAGE_MODELS = {"gpt-live-transcribe", "gpt-transcribe"}


def model() -> str:
    return os.getenv("REALTIME_MODEL") or DEFAULT_MODEL


def transcribe_model() -> str:
    return os.getenv("TRANSCRIBE_MODEL") or DEFAULT_TRANSCRIBE_MODEL


def transcription_config(lang: str | None = None) -> dict:
    m = language.mode(lang)
    name = transcribe_model()
    if name in _MULTI_LANGUAGE_MODELS:
        return {"model": name, "languages": language.TRANSCRIPTION_LANGUAGES[m], "keywords": language.keywords(m)}
    if m == "both":
        return {"model": name}  # single-language models auto-detect when no language is given
    return {"model": name, "language": m}


def opening_instructions(lang: str | None = None) -> str:
    """Instructions for the first response, which the page triggers once audio is ready."""
    return f'Say exactly: "{language.GREETINGS[language.mode(lang)]}"'


def intake_instructions(open_incidents: list[dict] | None = None, lang: str | None = None) -> str:
    text = INSTRUCTIONS.replace("{language_rule}", language.INTAKE_RULES[language.mode(lang)]) + REPORTING_RULES
    if open_incidents:
        listed = "\n".join(
            f"- {i['id']}: {i['type']} at {i['location']}. {i['summary']} ({i['reports']} report(s))"
            for i in open_incidents
        )
        text += LINKING_RULES.format(incidents=listed)
    return text


def session_config(open_incidents: list[dict] | None = None, lang: str | None = None) -> dict:
    """Realtime session for an intake call. `open_incidents` lets the agent link repeat reports.
    `lang` is en, th or both (see codex_hack.language); None uses FLOODLINK_LANGUAGE, default English."""
    return {
        "type": "realtime",
        "model": model(),
        "instructions": intake_instructions(open_incidents, lang),
        "tools": [REPORT_INCIDENT_TOOL],
        "tool_choice": "auto",
        "audio": {
            "input": {
                "transcription": transcription_config(lang),
                "turn_detection": {"type": "semantic_vad"},
                "noise_reduction": {"type": "near_field"},
            },
            "output": {"voice": VOICE},
        },
    }
