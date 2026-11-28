import asyncio

from tests.fakes import settle
from tests.flow import FLOOD, Flow


def run(scenario, ring_timeout_s=60.0):
    async def wrapper():
        flow = Flow(ring_timeout_s)
        try:
            return await scenario(flow)
        finally:
            await flow.close()

    return asyncio.run(wrapper())


def drain(sub):
    items = []
    while not sub.queue.empty():
        items.append(sub.queue.get_nowait())
    return items


def test_only_the_agency_is_rung():
    async def scenario(flow):
        police, rescue = flow.on_duty("police", "Somchai"), flow.on_duty("rescue", "Niran")
        drain(police), drain(rescue)
        call = await flow.caller()
        await flow.tool(call, "report_incident", FLOOD)
        return drain(police), drain(rescue)

    police_events, rescue_events = run(scenario)
    assert "ring" in [e["type"] for e in police_events]
    assert rescue_events == []


def test_first_answer_wins():
    async def scenario(flow):
        a, b = flow.on_duty("police", "Somchai"), flow.on_duty("police", "Anan")
        call = await flow.caller()
        await flow.tool(call, "report_incident", FLOOD)
        drain(b)
        first = await flow.answer("INC-1", "police", "Somchai")
        second = await flow.answer("INC-1", "police", "Anan")
        police = flow.store.get("INC-1").assignment("police")
        return first, second, drain(b), flow, (police.status, police.responder)

    first, second, b_events, flow, police = run(scenario)
    assert first.status_code == 200
    assert second.status_code == 409
    assert b_events[-1]["type"] == "ring_stop" and b_events[-1]["taken_by"] == "Somchai"
    assert police == ("in_briefing", "Somchai")
    briefing_session = flow.fake.realtime.calls.requests[-1]["session"]  # the 409 never reached OpenAI
    assert "record_response" in [t["name"] for t in briefing_session["tools"]]


def test_unknown_incident_or_agency_is_404():
    async def scenario(flow):
        flow.on_duty("police", "Somchai")
        call = await flow.caller()
        await flow.tool(call, "report_incident", FLOOD)
        return (await flow.answer("INC-9", "police", "X")).status_code, (await flow.answer("INC-1", "rescue", "X")).status_code

    assert run(scenario) == (404, 404)


def test_ring_times_out_and_tells_the_caller():
    async def scenario(flow):
        police = flow.on_duty("police", "Somchai")
        call = await flow.caller()
        await flow.tool(call, "report_incident", FLOOD)
        await asyncio.sleep(0.1)
        await settle()
        return flow, drain(police), call

    flow, events, call = run(scenario, ring_timeout_s=0.05)
    assert flow.store.get("INC-1").assignment("police").status == "unanswered"
    assert events[-1] == {"type": "ring_stop", "incident_id": "INC-1", "reason": "unanswered", "taken_by": None}
    assert any("did not answer" in m for m in flow.system_messages(call))


def test_failed_call_setup_rings_again():
    async def scenario(flow):
        flow.on_duty("police", "Somchai")
        call = await flow.caller()
        await flow.tool(call, "report_incident", FLOOD)
        flow.fake.realtime.calls.fail = True
        failed = await flow.answer("INC-1", "police", "Somchai")
        after_failure = flow.store.get("INC-1").assignment("police").status
        flow.fake.realtime.calls.fail = False
        retry = await flow.answer("INC-1", "police", "Somchai")
        return failed, after_failure, retry, flow.store.get("INC-1").assignment("police").status

    failed, after_failure, retry, final = run(scenario)
    assert failed.status_code == 502
    assert after_failure == "ringing"
    assert retry.status_code == 200
    assert final == "in_briefing"


def test_briefing_hang_up_before_deciding_rings_again():
    async def scenario(flow):
        police = flow.on_duty("police", "Somchai")
        call = await flow.caller()
        await flow.tool(call, "report_incident", FLOOD)
        await flow.answer("INC-1", "police", "Somchai")
        drain(police)
        await flow.hang_up(flow.last_call_id())
        status = flow.store.get("INC-1").assignment("police").status
        events = drain(police)
        again = await flow.answer("INC-1", "police", "Somchai")
        return status, events, again.status_code

    status, events, again = run(scenario)
    assert status == "ringing"
    assert events[-1]["type"] == "ring"
    assert again == 200


def test_briefing_hang_up_after_accepting_keeps_the_decision():
    async def scenario(flow):
        flow.on_duty("police", "Somchai")
        call = await flow.caller()
        await flow.tool(call, "report_incident", FLOOD)
        await flow.answer("INC-1", "police", "Somchai")
        briefing = flow.last_call_id()
        await flow.tool(briefing, "record_response", {"decision": "accept", "eta_minutes": 10})
        await flow.hang_up(briefing)
        return flow.store.get("INC-1").assignment("police")

    police = run(scenario)
    assert (police.status, police.responder, police.eta_minutes) == ("accepted", "Somchai", 10)
