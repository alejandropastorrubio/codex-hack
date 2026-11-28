"""Local server: pages, WebRTC call setup, live incident state and dispatch. The OpenAI key stays here."""

import asyncio
import logging
import os
import re
from pathlib import Path
from typing import Literal
from urllib.parse import quote

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel, ValidationError

from codex_hack import agent
from codex_hack.briefing import briefing_session_config
from codex_hack.dispatch import Dispatcher
from codex_hack.events import Broadcaster
from codex_hack.incidents import (
    AGENCIES, AGENCY_LABELS, Assignment, Incident, IncidentStore, NotRinging, minutes_since, now,
)
from codex_hack.sideband import CallSession, Connect

WEB_DIR = Path(__file__).resolve().parents[2] / "web"
SETUP_FAILED = {"error": "The voice service could not set up the call."}
FIRST_AGENCY = "police"

log = logging.getLogger("codex_hack")


class IncidentReport(BaseModel):
    incident_type: Literal["flood", "fire", "medical", "crime", "traffic", "other"] = "other"
    location: str
    summary: str
    injuries: str = "unknown"
    caller_name: str | None = None
    same_incident_id: str | None = None


def _call_id(answer) -> str | None:
    location = answer.response.headers.get("location", "")
    return location.rstrip("/").rsplit("/", 1)[-1] or None


def _header_safe(text: str) -> str:
    """HTTP headers are Latin-1 only. Thai text is percent-encoded; web/voice.js decodes it.
    Plain ASCII (the English greeting) is sent unchanged."""
    return text if text.isascii() else quote(text, safe=" .,:;!?'\"()-")


def whole_minutes(value) -> int | None:
    """Minutes from 5, 5.0, "5" or "5 minutes". None when there is no number above zero."""
    if value is None or isinstance(value, bool):
        return None
    found = re.search(r"\d+(?:\.\d+)?", str(value))
    minutes = round(float(found.group())) if found else 0
    return minutes if minutes > 0 else None


def says_nobody(injuries: str | None) -> bool:
    """True when a caller reported no one hurt, or did not know."""
    return (injuries or "").strip().lower().rstrip(".") in {"", "none", "no", "nobody", "no one", "unknown", "not known"}


def on_the_way(incident: Incident) -> str | None:
    """For a repeat caller: who accepted, and the time left on the arrival time they gave."""
    parts = []
    for a in incident.assignments:
        if a.status != "accepted":
            continue
        who = f"{a.responder} from {AGENCY_LABELS[a.agency]}" if a.responder else AGENCY_LABELS[a.agency]
        if a.eta_minutes is None or not a.accepted_at:
            parts.append(f"{who} is already on the way")
            continue
        left = a.eta_minutes - minutes_since(a.accepted_at)
        when = f"should arrive in about {left} minute{'' if left == 1 else 's'}" if left > 0 else "should be arriving about now"
        parts.append(f"{who} is already on the way and {when}")
    return "; ".join(parts) or None


def create_app(
    client: AsyncOpenAI | None = None, *, connect: Connect | None = None, ring_timeout_s: float | None = None,
) -> FastAPI:
    app = FastAPI(title="Bangkok emergency line")
    app.state.client = client

    def openai_client() -> AsyncOpenAI:
        if app.state.client is None:
            app.state.client = AsyncOpenAI()
        return app.state.client

    def default_connect(call_id: str):
        return openai_client().realtime.connect(call_id=call_id, max_retries=0)

    broadcaster = Broadcaster()
    store = IncidentStore(publish=broadcaster.publish_incident)
    broadcaster.store = store
    sessions: dict[str, CallSession] = {}
    tasks: set[asyncio.Task] = set()

    # Relays into live conversations

    async def tell(session: CallSession, text: str) -> None:
        try:
            await session.send_system(text)
        except Exception:  # noqa: BLE001  one dead socket must not fail the tool or skip the other listeners
            log.exception("relay to %s failed", session.call_id[-6:])

    async def tell_callers(incident: Incident, text: str) -> None:
        for report in incident.reports:
            session = sessions.get(report.call_id)
            if report.connected and session:
                await tell(session, text)

    async def tell_briefings(incident: Incident, text: str) -> None:
        for assignment in incident.assignments:
            session = sessions.get(assignment.briefing_call_id or "")
            if assignment.status == "in_briefing" and session:
                await tell(session, text)

    async def on_unanswered(incident: Incident, assignment: Assignment) -> None:
        await tell_callers(
            incident,
            f"Dispatch update: {AGENCY_LABELS[assignment.agency]} did not answer. A dispatcher is arranging "
            "another unit. Tell the caller now.",
        )

    timeout = ring_timeout_s if ring_timeout_s is not None else float(os.getenv("RING_TIMEOUT_S") or 90)
    dispatcher = Dispatcher(store, broadcaster, timeout, on_unanswered)
    app.state.store, app.state.broadcaster, app.state.dispatcher, app.state.sessions = (
        store, broadcaster, dispatcher, sessions,
    )

    # Tools

    async def report_incident(call_id: str, args: dict) -> dict:
        try:
            report = IncidentReport(**args)
        except ValidationError as exc:
            return {"error": f"Invalid arguments: {exc.errors()[0]['msg']}. Fix them and call again."}
        details = {"summary": report.summary, "injuries": report.injuries}
        caller_name = (report.caller_name or "").strip()[:60] or None

        existing = store.report_for_call(call_id)
        if existing:
            incident = existing[0]
            # The caller's own report always keeps what they said, and their name once they give it.
            store.update_report(call_id, summary=report.summary, injuries=report.injuries, caller_name=caller_name)
            # Only the caller who created the incident can correct where it is.
            created_it = incident.reports[0].call_id == call_id
            new = report.location.strip()
            moved = new if created_it and new.casefold() != incident.location.casefold() else None
            # An earlier caller must not overwrite what a later caller reported, and "none" or "unknown"
            # never erases a person already reported in danger.
            if incident.reports[-1].call_id != call_id:
                details["summary"] = None
            if says_nobody(report.injuries) and not says_nobody(incident.injuries):
                details["injuries"] = None
            incident = store.update_details(incident.id, location=moved, **details)
            if moved:
                await tell_briefings(incident, f"Location corrected by the caller: {moved}. Tell the responder now.")
            return {"status": "updated", "incident_id": incident.id,
                    "instruction": "Recorded. Acknowledge in a word or two."}

        wanted = (report.same_incident_id or "").strip().upper()
        target = store.get(wanted)
        if wanted and not target:
            # Creating a second incident here would ring police again for the same flood.
            known = ", ".join(i.id for i in store.open_incidents()) or "none"
            return {"error": f"There is no incident {wanted}. Open incidents: {known}. Use one of those ids, "
                    "or leave same_incident_id out if this is a new incident."}
        if target:
            if says_nobody(report.injuries) and not says_nobody(target.injuries):
                details["injuries"] = target.injuries  # keep the person already reported in danger
            incident = store.link_report(target.id, call_id=call_id, caller_name=caller_name, **details)
            await tell_briefings(
                incident,
                f"New report from another caller: {report.summary} Hurt or trapped: {report.injuries}. "
                "Tell the responder now.",
            )
            coming = on_the_way(incident)
            instruction = (
                f"Tell the caller this incident is already reported and {coming}."
                if coming else
                "Tell the caller this incident is already reported and help is already being arranged."
            )
            return {
                "status": "linked", "incident_id": incident.id,
                "agencies": [{"agency": AGENCY_LABELS[a.agency], "status": a.status} for a in incident.assignments],
                "instruction": f"{instruction} Tell them to stay on the line. One or two short sentences. Do not repeat what they told you.",
            }

        incident = store.create(call_id=call_id, type=report.incident_type, location=report.location,
                              caller_name=caller_name, **details)
        # Every new incident goes to police first; only a responder brings in the rescue center.
        assignment, _ = dispatcher.dispatch(incident.id, FIRST_AGENCY)
        label = AGENCY_LABELS[FIRST_AGENCY]
        if assignment.status == "no_unit":
            return {"status": "no_unit", "incident_id": incident.id, "agency": label,
                    "instruction": "In one short sentence, say no unit is on duty right now and a dispatcher will "
                    "follow up, and tell the caller to stay on the line. Do not repeat what they told you."}
        return {"status": "dispatched", "incident_id": incident.id, "agency": label,
                "responders_on_duty": broadcaster.on_duty(FIRST_AGENCY),
                "instruction": f"In one short sentence, say {label} is being alerted now and tell the caller to stay "
                "on the line. Do not repeat what they told you. Nobody has accepted yet: do not say anyone is on the way."}

    async def record_response(call_id: str, args: dict) -> dict:
        incident, agency = store.incident_for_call(call_id)
        label = AGENCY_LABELS[agency]
        assignment = incident.assignment(agency)
        if assignment.status == "handed_over":
            return {"recorded": False, "instruction": f"This responder already passed the incident to "
                    f"{AGENCY_LABELS[assignment.handed_to]}. End the call in a few words."}
        decision = str(args.get("decision") or "").strip().lower()
        if decision not in {"accept", "decline"}:
            # Anything unclear must not be stored, least of all as a decline that callers then hear.
            return {"recorded": False, "error": "decision must be accept or decline.",
                    "instruction": "Ask the responder whether they accept or decline."}
        if decision == "accept":
            eta = whole_minutes(args.get("eta_minutes"))
            store.update_assignment(incident.id, agency, status="accepted", eta_minutes=eta, accepted_at=now())
            about = f" and will arrive in about {eta} minutes" if eta else ""
            await tell_callers(incident, f"Dispatch update: {label} accepted. {assignment.responder} is on the way{about}. "
                               "Tell the caller now.")
        else:
            store.update_assignment(incident.id, agency, status="declined", reason=args.get("reason") or None)
            await tell_callers(incident, f"Dispatch update: {label} could not take it. A dispatcher is arranging "
                               "another unit. Tell the caller now.")
        return {"recorded": True, "decision": decision,
                "instruction": "Acknowledge in a word or two and end the call. Do not repeat the decision or the arrival time."}

    async def request_agency(call_id: str, args: dict) -> dict:
        incident, from_agency = store.incident_for_call(call_id)
        target = args.get("agency")
        if target not in AGENCIES:
            return {"error": "agency must be police or rescue."}
        hand_over = args.get("hand_over") in (True, "true", "True")
        if hand_over and target == from_agency:
            return {"error": "That is the responder's own agency. Record their decision with record_response."}
        label = AGENCY_LABELS[target]
        existing = incident.assignment(target)
        if existing:
            # Passing the incident only makes sense to an agency that can still take it.
            if hand_over and existing.status not in {"declined", "unanswered", "no_unit", "handed_over"}:
                store.update_assignment(incident.id, from_agency, status="handed_over", handed_to=target)
                return {"already_dispatched": True, "handed_over": True, "agency": label, "status": existing.status,
                        "instruction": f"In a few words, tell the responder {label} is already on it and has the incident now, "
                        "then end the call."}
            return {"already_dispatched": True, "agency": label, "status": existing.status,
                    "responder": existing.responder, "eta_minutes": existing.eta_minutes,
                    "instruction": "Tell the responder this agency is already on it, with its status."}
        requested_by = {"name": incident.assignment(from_agency).responder, "agency": from_agency,
                        "reason": args.get("reason") or ""}
        assignment, _ = dispatcher.dispatch(incident.id, target, requested_by)
        if assignment.status != "ringing":
            return {"dispatched": False, "agency": label, "status": assignment.status,
                    "instruction": "Tell the responder no unit of that agency is on duty right now."}
        if hand_over:
            store.update_assignment(incident.id, from_agency, status="handed_over", handed_to=target)
            return {"dispatched": True, "handed_over": True, "agency": label, "status": assignment.status,
                    "instruction": f"In a few words, tell the responder {label} is being alerted and has the incident now, "
                    "then end the call."}
        return {"dispatched": True, "agency": label, "status": assignment.status,
                "instruction": "Tell the responder the agency is being alerted."}

    # Sessions

    def on_close(call_id: str) -> None:
        sessions.pop(call_id, None)
        found = store.incident_for_call(call_id)
        if found and found[1] and found[0].assignment(found[1]).status == "in_briefing":
            incident, agency = found
            asked = next((a for a in incident.assignments
                          if a.requested_by and a.requested_by.get("agency") == agency), None)
            # Asked for another agency and left undecided: a handover, but only if that agency can still take it.
            if asked and asked.status in {"ringing", "in_briefing", "accepted"}:
                store.update_assignment(incident.id, agency, status="handed_over", handed_to=asked.agency)
            else:
                dispatcher.release(incident.id, agency)  # hung up before deciding: ring again
        store.mark_disconnected(call_id)

    def start_session(call_id: str, input_role: str, tools: dict) -> None:
        session = CallSession(
            call_id, connect=connect or default_connect, input_role=input_role,
            on_line=store.append_line, tools=tools, on_close=on_close,
        )
        sessions[call_id] = session
        task = asyncio.create_task(session.run())
        tasks.add(task)
        task.add_done_callback(tasks.discard)

    intake_tools = {"report_incident": report_incident}
    briefing_tools = {"record_response": record_response, "request_agency": request_agency}

    # Pages

    @app.get("/")
    async def call_page() -> FileResponse:
        return FileResponse(WEB_DIR / "call.html")

    @app.get("/officer")
    @app.get("/police")
    @app.get("/rescue")
    async def officer_page() -> FileResponse:
        # One page; /police and /rescue lock the agency and its look.
        return FileResponse(WEB_DIR / "officer.html")

    @app.get("/dashboard")
    async def dashboard_page() -> FileResponse:
        return FileResponse(WEB_DIR / "dashboard.html")

    @app.get("/command")
    async def command_page() -> RedirectResponse:
        # Police command dashboard (add-police-command-dashboard); its assets load relative to /web/command/.
        return RedirectResponse("/web/command/index.html")

    app.mount("/web", StaticFiles(directory=WEB_DIR), name="web")

    @app.post("/api/reset")
    async def reset() -> dict:
        # Restart the demo: the command dashboard's restart button clears every incident, call and ring.
        # Calls still open are hung up first, so no agent carries the old run in its context: the next call
        # starts with no open incidents and never hears "this was already reported".
        open_calls = list(sessions)
        for call_id in open_calls:
            try:
                await openai_client().realtime.calls.hangup(call_id)
            except Exception:
                logging.getLogger(__name__).warning("reset: could not hang up %s", call_id)
        for task in list(tasks):
            task.cancel()
        sessions.clear()
        dispatcher.reset()
        store.reset()
        broadcaster.publish_reset()
        return {"reset": True, "hung_up": len(open_calls)}

    @app.get("/health")
    async def health() -> dict:
        return {"ok": True, "model": agent.model(), "transcription": agent.transcribe_model()}

    # API

    @app.get("/api/events")
    async def events(role: str = "dashboard", agency: str | None = None, name: str | None = None):
        if role == "officer":
            name = (name or "").strip()[:40]
            if agency not in AGENCIES or not name:
                return JSONResponse({"error": "Officer streams need a name and an agency."}, status_code=400)
            sub = broadcaster.subscribe("officer", agency, name)
        else:
            sub = broadcaster.subscribe("dashboard")
        return StreamingResponse(
            broadcaster.stream(sub), media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/api/call")
    async def create_call(request: Request) -> Response:
        offer = (await request.body()).decode()
        if not offer.strip():
            return JSONResponse({"error": "Empty SDP offer."}, status_code=400)
        open_incidents = [
            {"id": i.id, "type": i.type, "location": i.location, "summary": i.summary, "reports": len(i.reports)}
            for i in store.open_incidents()
        ]
        try:
            answer = await openai_client().realtime.calls.create(
                sdp=offer, session=agent.session_config(open_incidents, lang=request.query_params.get("lang"))
            )
        except OpenAIError as exc:
            # Upstream messages can echo part of the key, so they stay in the server log.
            log.error("call setup failed: %s", exc)
            return JSONResponse(SETUP_FAILED, status_code=502)
        call_id = _call_id(answer)
        if call_id:
            start_session(call_id, "caller", intake_tools)
        else:
            log.warning("no call id in the call setup response; incidents will not be reported")
        return Response(
            content=answer.text, media_type="application/sdp",
            headers={"X-Opening-Instructions": _header_safe(agent.opening_instructions(request.query_params.get("lang")))},
        )

    @app.post("/api/officer/call")
    async def officer_call(request: Request, incident: str, agency: str, name: str) -> Response:
        offer = (await request.body()).decode()
        if not offer.strip():
            return JSONResponse({"error": "Empty SDP offer."}, status_code=400)
        name = name.strip()[:40] or "Responder"
        try:
            dispatcher.claim(incident, agency, name)
        except KeyError:
            return JSONResponse({"error": "No such incident for this agency."}, status_code=404)
        except NotRinging as exc:
            return JSONResponse({"error": f"Already {exc}."}, status_code=409)
        current = store.get(incident)
        try:
            answer = await openai_client().realtime.calls.create(
                sdp=offer, session=briefing_session_config(current, agency, request.query_params.get("lang"))
            )
        except OpenAIError as exc:
            log.error("briefing call setup failed: %s", exc)
            dispatcher.release(incident, agency)
            return JSONResponse(SETUP_FAILED, status_code=502)
        call_id = _call_id(answer)
        if not call_id:
            # Without the call id there is no sideband: the briefing could not record anything.
            log.error("no call id in the briefing call setup response")
            dispatcher.release(incident, agency)
            return JSONResponse(SETUP_FAILED, status_code=502)
        store.register_briefing(incident, agency, call_id)
        start_session(call_id, "responder", briefing_tools)
        return Response(content=answer.text, media_type="application/sdp")

    return app
