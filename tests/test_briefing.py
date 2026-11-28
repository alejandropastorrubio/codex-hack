import asyncio

from codex_hack.briefing import briefing_session_config
from tests.fakes import ev, settle
from tests.flow import FLOOD, TRAPPED, Flow


def run(scenario):
    async def wrapper():
        flow = Flow()
        try:
            return await scenario(flow)
        finally:
            await flow.close()

    return asyncio.run(wrapper())


async def say(flow, call_id, item_id, text):
    flow.connector.conns[call_id].push(
        ev("input_audio_buffer.committed", item_id=item_id),
        ev("conversation.item.input_audio_transcription.completed", item_id=item_id, transcript=text),
    )
    await settle()


async def police_briefing(flow):
    """Two linked reports, police answered. Returns the police briefing call id."""
    flow.subs = {"police": flow.on_duty("police", "Somchai"), "rescue": flow.on_duty("rescue", "Niran")}
    first = await flow.caller()
    await say(flow, first, "c1", "Asok is flooded knee-high.")
    await flow.tool(first, "report_incident", FLOOD)
    second = await flow.caller()
    await say(flow, second, "c2", "There is an old lady stuck in her car.")
    await flow.tool(second, "report_incident", TRAPPED)
    await flow.answer("INC-1", "police", "Somchai")
    return flow.last_call_id(), first, second


def test_instructions_hold_the_facts():
    async def scenario(flow):
        await police_briefing(flow)
        return flow.fake.realtime.calls.requests[-1]["session"]

    session = run(scenario)
    text = session["instructions"]
    assert "Somchai from Police (191)" in text
    assert "Asok junction, Sukhumvit" in text and "elderly woman" in text
    assert "Number of callers: 2" in text
    assert "Asok is flooded knee-high." in text  # caller 1 transcript
    assert "There is an old lady stuck in her car." in text  # caller 2 transcript
    assert "I don't have that information" in text
    assert {t["name"] for t in session["tools"]} == {"record_response", "request_agency"}


def test_escalation_briefing_names_who_asked():
    async def scenario(flow):
        briefing, _, _ = await police_briefing(flow)
        await flow.tool(briefing, "request_agency", {"agency": "rescue", "reason": "rescue boat for a trapped woman"})
        incident = flow.store.get("INC-1")
        await flow.answer("INC-1", "rescue", "Niran")
        return briefing_session_config(incident, "rescue")["instructions"]

    text = run(scenario)
    assert "Somchai from Police (191) requested you" in text
    assert "Requested by Somchai of Police (191): rescue boat for a trapped woman" in text
    assert "Police (191) being briefed (Somchai)" in text


def test_accept_and_decline_are_recorded():
    async def scenario(flow):
        briefing, _, _ = await police_briefing(flow)
        accepted = await flow.tool(briefing, "record_response", {"decision": "accept", "eta_minutes": 5})
        police = flow.store.get("INC-1").assignment("police")
        snapshot = (police.status, police.responder, police.eta_minutes)
        await flow.tool(briefing, "record_response", {"decision": "decline", "reason": "on another call"})
        return accepted, snapshot, flow.store.get("INC-1").assignment("police")

    accepted, snapshot, police = run(scenario)
    assert accepted["recorded"] is True
    assert snapshot == ("accepted", "Somchai", 5)
    assert (police.status, police.reason) == ("declined", "on another call")


def test_request_agency_dispatches_once():
    async def scenario(flow):
        briefing, _, _ = await police_briefing(flow)
        first = await flow.tool(briefing, "request_agency", {"agency": "rescue", "reason": "rescue boat"})
        rescue_sub = flow.subs["rescue"]
        while not rescue_sub.queue.empty():
            rescue_sub.queue.get_nowait()
        again = await flow.tool(briefing, "request_agency", {"agency": "rescue", "reason": "rescue boat"})
        return first, again, flow.store.get("INC-1"), rescue_sub.queue.empty()

    first, again, incident, no_new_ring = run(scenario)
    assert no_new_ring
    assert first["dispatched"] is True and first["status"] == "ringing"
    rescue = incident.assignment("rescue")
    assert rescue.requested_by == {"name": "Somchai", "agency": "police", "reason": "rescue boat"}
    assert again["already_dispatched"] is True and again["status"] == "ringing"
    assert [a.agency for a in incident.assignments] == ["police", "rescue"]
