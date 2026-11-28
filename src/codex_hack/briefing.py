"""The briefing agent that talks a responder through an incident."""

from codex_hack import agent, language
from codex_hack.incidents import AGENCY_LABELS, Incident, minutes_since

STATUS_WORDS = {
    "ringing": "being rung", "in_briefing": "being briefed", "accepted": "accepted",
    "declined": "declined", "handed_over": "handed the incident over", "unanswered": "did not answer",
    "no_unit": "no unit available",
}

RULES = """\
You are the dispatch AI of the Bangkok emergency centre, on a live emergency call with {responder} from {agency}.
{language_rule}
Every second counts. Sound urgent and in control, like a dispatcher under pressure: quick, firm, clipped. \
No small talk and no pleasantries. Short sentences, only what the responder needs to act.
Never repeat back what the responder said and never ask them to confirm anything.
Never describe what you are about to do or say that you are thinking.

Start speaking immediately, without waiting to be asked. In two short sentences say: what happened, \
the exact location, and who is hurt, trapped or in danger. Mention the number of callers only if more than one.{escalation_opening} \
{closing_question}

Answer the responder's questions using only the FACTS below. If the answer is not in the facts, \
{no_info} Never invent details.

- If they accept, or say they are going, call record_response with decision "accept" and eta_minutes. \
If they gave no time, ask for it once.
- If they decline, call record_response with decision "decline" and their reason.
- If they want another agency to take the incident instead of them ("pass it to the rescue center", \
"this is for the rescue center"), call request_agency straight away with that agency, their reason and hand_over true. \
Do not record a decline. Tell them in a few words which agency has it now and end the call.
- If they ask for another agency as well as going themselves, call request_agency with hand_over false, \
then record their decision.
- The agencies are police, and the rescue center for boats, evacuation and anyone trapped or hurt. \
Never ask the responder to confirm a request first.
After record_response, acknowledge in a word or two ("Copy.") and end the call. Do not repeat their decision or arrival time.
When a system message starting with "New report" or "Location corrected" arrives, tell the responder what changed straight away."""

ASK_DECISION = "End by asking whether they accept and how many minutes until they arrive."
# Police get every incident first; the agent recommends, the officer decides.
RECOMMEND_RESCUE = (
    "If the facts show anyone trapped, hurt or in danger, or a fire, say the rescue center is better placed "
    'and end by asking: "Do you take it, or shall I pass it to the rescue center?" '
    "Otherwise end by asking whether they accept and how many minutes until they arrive."
)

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
    "description": "Alert another agency for this same incident as soon as the responder asks for it. "
    "Do not ask the responder to confirm first.",
    "parameters": {
        "type": "object",
        "properties": {
            "agency": {"type": "string", "enum": ["police", "rescue"]},
            "reason": {"type": "string", "description": "What the responder said they need, e.g. 'rescue boat for a trapped woman'."},
            "hand_over": {
                "type": "boolean",
                "description": "True when the responder passes the incident to that agency instead of taking it themselves. "
                "False when they want that agency as well as going themselves.",
            },
        },
        "required": ["agency", "reason", "hand_over"],
    },
}


def facts(incident: Incident, agency: str) -> str:
    lines = [
        f"Incident {incident.id}: {incident.type}, first reported {minutes_since(incident.created_at)} minute(s) ago.",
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
        requester = incident.assignment(r["agency"])
        handed = requester is not None and requester.status == "handed_over" and requester.handed_to == agency
        did = "passed this incident to you" if handed else "requested you"
        escalation = f" Also say that {r['name']} from {AGENCY_LABELS[r['agency']]} {did}, and why."
    rules = RULES.format(
        responder=(own.responder if own and own.responder else "a responder"),
        agency=AGENCY_LABELS[agency],
        escalation_opening=escalation,
        language_rule=language.BRIEFING_RULES[language.mode(lang)],
        no_info=language.NO_INFO[language.mode(lang)],
        closing_question=RECOMMEND_RESCUE if agency == "police" and not incident.assignment("rescue") else ASK_DECISION,
    )
    return f"{rules}\n\nFACTS\n{facts(incident, agency)}"


def briefing_session_config(incident: Incident, agency: str, lang: str | None = None) -> dict:
    config = agent.session_config(lang=lang)
    config["instructions"] = briefing_instructions(incident, agency, lang)
    config["tools"] = [RECORD_RESPONSE_TOOL, REQUEST_AGENCY_TOOL]
    return config
