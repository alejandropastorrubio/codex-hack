"""The briefing agent that talks a responder through an incident."""

from datetime import UTC, datetime

from codex_hack import agent, language
from codex_hack.incidents import AGENCY_LABELS, Incident

STATUS_WORDS = {
    "ringing": "being rung", "in_briefing": "being briefed", "accepted": "accepted",
    "declined": "declined", "unanswered": "did not answer", "no_unit": "no unit available",
}

RULES = """\
You are the dispatch AI of the Bangkok emergency centre, on a voice call with {responder} from {agency}.
{language_rule}

Never describe what you are about to do or say that you are thinking: go straight to the next question or answer.

Start speaking immediately, without waiting to be asked. In two or three sentences say: what happened, \
the exact location, who is hurt, trapped or in danger, and how many callers reported it.{escalation_opening}

Then answer the responder's questions using only the FACTS below. If the answer is not in the facts, \
{no_info} Never invent details.

Ask whether they accept the incident and how many minutes until they arrive.
- If they accept, call record_response with decision "accept" and eta_minutes.
- If they decline, call record_response with decision "decline" and their reason.
- If they ask for another agency (police, or the rescue center for boats, evacuation and anyone trapped or hurt), \
first ask "To confirm: you want <agency>, for <reason>?" and wait for their yes. Only after they say yes, \
call request_agency with that agency and their reason, then tell them the result. If they say no, do not call it.
After record_response, confirm in one sentence and say goodbye.
When a system message starting with "New report" arrives, tell the responder what is new straight away."""

RECORD_RESPONSE_TOOL = {
    "type": "function",
    "name": "record_response",
    "description": "Record whether the responder accepts or declines the incident.",
    "parameters": {
        "type": "object",
        "properties": {
            "decision": {"type": "string", "enum": ["accept", "decline"]},
            "eta_minutes": {"type": "integer", "description": "Minutes until they arrive. Required when accepting."},
            "reason": {"type": "string", "description": "Why they decline, if they said."},
        },
        "required": ["decision"],
    },
}

REQUEST_AGENCY_TOOL = {
    "type": "function",
    "name": "request_agency",
    "description": "Alert another agency for this same incident, at the responder's request. "
    "Call it only after you asked the responder to confirm the agency and they said yes.",
    "parameters": {
        "type": "object",
        "properties": {
            "agency": {"type": "string", "enum": ["police", "rescue"]},
            "reason": {"type": "string", "description": "What the responder said they need, e.g. 'rescue boat for a trapped woman'."},
        },
        "required": ["agency", "reason"],
    },
}


def _minutes_ago(timestamp: str) -> int:
    return max(0, int((datetime.now(UTC) - datetime.fromisoformat(timestamp)).total_seconds() // 60))


def facts(incident: Incident, agency: str) -> str:
    lines = [
        f"Incident {incident.id}: {incident.type}, first reported {_minutes_ago(incident.created_at)} minute(s) ago.",
        f"Location: {incident.location}",
        f"Situation now: {incident.summary}",
        f"Hurt, trapped or in danger: {incident.injuries}",
        f"Number of callers: {len(incident.reports)}",
    ]
    others = [a for a in incident.assignments if a.agency != agency]
    if others:
        lines.append("Other agencies on this incident: " + "; ".join(
            f"{AGENCY_LABELS[a.agency]} {STATUS_WORDS.get(a.status, a.status)}"
            + (f" ({a.responder})" if a.responder else "")
            + (f", about {a.eta_minutes} min away" if a.eta_minutes else "")
            for a in others
        ))
    own = incident.assignment(agency)
    if own and own.requested_by:
        r = own.requested_by
        lines.append(f"Requested by {r['name']} of {AGENCY_LABELS[r['agency']]}: {r['reason']}")
    for n, report in enumerate(incident.reports, start=1):
        # Every caller's own report and words, so details from earlier callers are never lost.
        name = f" ({report.caller_name})" if report.caller_name else ""
        lines.append(f"\nCaller {n}{name}:")
        if report.summary:
            lines.append(f"  Reported: {report.summary}")
        if report.injuries:
            lines.append(f"  Hurt, trapped or in danger: {report.injuries}")
        lines.append("  Conversation:")
        lines.extend(f"    {line.role}: {line.text}" for line in report.transcript if line.text)
    return "\n".join(lines)


def briefing_instructions(incident: Incident, agency: str, lang: str | None = None) -> str:
    own = incident.assignment(agency)
    escalation = ""
    if own and own.requested_by:
        r = own.requested_by
        escalation = f" Also say that {r['name']} from {AGENCY_LABELS[r['agency']]} requested you, and why."
    rules = RULES.format(
        responder=(own.responder if own and own.responder else "a responder"),
        agency=AGENCY_LABELS[agency],
        escalation_opening=escalation,
        language_rule=language.BRIEFING_RULES[language.mode(lang)],
        no_info=language.NO_INFO[language.mode(lang)],
    )
    return f"{rules}\n\nFACTS\n{facts(incident, agency)}"


def briefing_session_config(incident: Incident, agency: str, lang: str | None = None) -> dict:
    config = agent.session_config(lang=lang)
    config["instructions"] = briefing_instructions(incident, agency, lang)
    config["tools"] = [RECORD_RESPONSE_TOOL, REQUEST_AGENCY_TOOL]
    return config
