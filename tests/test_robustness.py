"""Edge cases found in the pre-demo review: odd tool arguments, dead sockets, impossible handovers."""

import asyncio

from codex_hack import agent
from codex_hack.server import whole_minutes
from codex_hack.sideband import CallSession
from tests.fakes import FakeConn, ev, settle
from tests.flow import FLOOD, TRAPPED, Flow


def run(scenario, **kwargs):
    async def wrapper():
        flow = Flow(**kwargs)
        try:
            return await scenario(flow)
        finally:
            await flow.close()

    return asyncio.run(wrapper())


async def police_briefing(flow, rescue_on_duty=True):
    flow.on_duty("police", "Roberto")
    rescue = flow.on_duty("rescue", "Alonso") if rescue_on_duty else None
    caller = await flow.caller()
    await flow.tool(caller, "report_incident", FLOOD)
    await flow.answer("INC-1", "police", "Roberto")
    return caller, flow.last_call_id(), rescue


def test_whole_minutes_reads_what_a_model_may_send():
    assert [whole_minutes(v) for v in (5, 5.0, "5", " 5 ", "5 minutes", "about 12")] == [5, 5, 5, 5, 5, 12]
    assert [whole_minutes(v) for v in (None, "", "soon", 0, True)] == [None] * 5


def test_unclear_decision_is_not_recorded_as_a_decline():
    async def scenario(flow):
        caller, police, _ = await police_briefing(flow)
        outputs = [await flow.tool(police, "record_response", args) for args in ({}, {"decision": "maybe"})]
        # Read the state while the call is still up: hanging up afterwards rings police again by design.
        return flow.store.get("INC-1").assignment("police").status, flow.system_messages(caller), outputs

    status, heard, outputs = run(scenario)
    assert all(o["recorded"] is False and "accept or decline" in o["instruction"] for o in outputs)
    assert status == "in_briefing"
    assert not any(m.startswith("Dispatch update") for m in heard)


def test_accept_keeps_the_minutes_however_they_are_written():
    async def scenario(flow):
        caller, police, _ = await police_briefing(flow)
        await flow.tool(police, "record_response", {"decision": "Accept", "eta_minutes": "5 minutes"})
        return flow, caller

    flow, caller = run(scenario)
    police = flow.store.get("INC-1").assignment("police")
    assert (police.status, police.eta_minutes) == ("accepted", 5)
    assert "about 5 minutes" in flow.system_messages(caller)[-1]


def test_unknown_incident_id_is_an_error_not_a_second_incident():
    async def scenario(flow):
        flow.on_duty("police", "Roberto")
        first = await flow.caller()
        await flow.tool(first, "report_incident", FLOOD)
        second = await flow.caller()
        wrong = await flow.tool(second, "report_incident", {**TRAPPED, "same_incident_id": "INC-9"})
        right = await flow.tool(second, "report_incident", {**TRAPPED, "same_incident_id": " inc-1 "})
        return flow, wrong, right

    flow, wrong, right = run(scenario)
    assert "INC-1" in wrong["error"]
    assert right["status"] == "linked"
    assert list(flow.store.incidents) == ["INC-1"] and len(flow.store.get("INC-1").reports) == 2


def test_an_earlier_caller_cannot_erase_the_person_in_danger():
    async def scenario(flow):
        flow.on_duty("police", "Roberto")
        first = await flow.caller()
        await flow.tool(first, "report_incident", FLOOD)
        second = await flow.caller()
        await flow.tool(second, "report_incident", TRAPPED)
        await flow.tool(first, "report_incident", FLOOD)  # caller one's agent reports again, still "none"
        third = await flow.caller()
        await flow.tool(third, "report_incident", {**TRAPPED, "summary": "Still flooded.", "injuries": "unknown"})
        return flow.store.get("INC-1")

    incident = run(scenario)
    assert incident.injuries == "Elderly woman trapped in car"
    assert incident.summary == "Still flooded." and len(incident.reports) == 3


def test_one_dead_caller_socket_does_not_block_the_others():
    async def scenario(flow):
        caller, police, _ = await police_briefing(flow)
        second = await flow.caller()
        await flow.tool(second, "report_incident", TRAPPED)

        async def broken(text):
            raise ConnectionError("socket gone")

        flow.app.state.sessions[caller].send_system = broken
        output = await flow.tool(police, "record_response", {"decision": "accept", "eta_minutes": 5})
        return flow, second, output

    flow, second, output = run(scenario)
    assert output["recorded"] is True
    assert any(m.startswith("Dispatch update") for m in flow.system_messages(second))


def test_hang_up_is_not_a_handover_when_the_other_agency_cannot_take_it():
    async def scenario(flow):
        _, police, _ = await police_briefing(flow, rescue_on_duty=False)
        output = await flow.tool(police, "request_agency", {"agency": "rescue", "reason": "needs a boat", "hand_over": False})
        await flow.hang_up(police)
        return flow, output

    flow, output = run(scenario)
    incident = flow.store.get("INC-1")
    assert output["dispatched"] is False and incident.assignment("rescue").status == "no_unit"
    assert incident.assignment("police").status == "ringing"  # police still holds it and is rung again


def test_handover_to_own_agency_is_refused():
    async def scenario(flow):
        _, police, _ = await police_briefing(flow)
        output = await flow.tool(police, "request_agency", {"agency": "police", "reason": "mine", "hand_over": True})
        return flow.store.get("INC-1").assignment("police").status, output

    status, output = run(scenario)
    assert "own agency" in output["error"]
    assert status == "in_briefing"


def test_handover_flag_sent_as_text_still_hands_over():
    async def scenario(flow):
        _, police, _ = await police_briefing(flow)
        return flow, await flow.tool(police, "request_agency", {"agency": "rescue", "reason": "boat", "hand_over": "true"})

    flow, output = run(scenario)
    assert output["handed_over"] is True
    assert flow.store.get("INC-1").assignment("police").status == "handed_over"


def test_briefing_without_a_call_id_rings_again():
    async def scenario(flow):
        flow.on_duty("police", "Roberto")
        caller = await flow.caller()
        await flow.tool(caller, "report_incident", FLOOD)

        original = flow.fake.realtime.calls.create

        async def no_location(**kwargs):
            answer = await original(**kwargs)
            answer.response.headers = {}
            return answer

        flow.fake.realtime.calls.create = no_location
        response = await flow.answer("INC-1", "police", "Roberto")
        return flow, response

    flow, response = run(scenario)
    assert response.status_code == 502
    assert flow.store.get("INC-1").assignment("police").status == "ringing"


def test_rejected_response_create_is_asked_again():
    """A relay that loses the race with a response started by the caller's speech is still spoken."""
    async def scenario():
        conn = FakeConn()
        session = CallSession("rtc_1", connect=lambda call_id: conn, input_role="caller",
                              on_line=lambda *a: None, tools={})
        task = asyncio.create_task(session.run())
        await settle()
        await session.send_system("Dispatch update: accepted.")
        error = ev("error", error=ev("error", code="conversation_already_has_active_response"))
        conn.push(error, ev("response.done"))
        await settle()
        conn.close()
        await task
        return conn.sent_types()

    assert run_plain(scenario).count("response.create") == 2


def test_two_relays_at_once_are_sent_once_each():
    async def scenario():
        conn = FakeConn()
        real_send = conn.send

        async def slow_send(event):
            await asyncio.sleep(0)
            await real_send(event)

        conn.send = slow_send
        session = CallSession("rtc_1", connect=lambda call_id: conn, input_role="caller",
                              on_line=lambda *a: None, tools={})
        task = asyncio.create_task(session.run())
        await settle()
        await asyncio.gather(session.send_system("first"), session.send_system("second"))
        await settle()
        texts = [e["item"]["content"][0]["text"] for e in conn.sent if e.get("item", {}).get("role") == "system"]
        creates = conn.sent_types().count("response.create")
        conn.push(ev("response.done"))
        await settle()
        texts_after = [e["item"]["content"][0]["text"] for e in conn.sent if e.get("item", {}).get("role") == "system"]
        conn.close()
        await task
        return texts, creates, texts_after

    texts, creates, texts_after = run_plain(scenario)
    assert creates == 1 and texts == ["first"]
    assert texts_after == ["first", "second"]  # the second waits for the response in flight


def test_sideband_retries_when_it_cannot_attach(monkeypatch):
    monkeypatch.setattr("codex_hack.sideband.ATTACH_RETRY_S", 0)

    async def scenario():
        conn = FakeConn()
        attempts = []

        class Refused:
            async def __aenter__(self):
                raise ConnectionError("call not ready")

            async def __aexit__(self, *exc):
                return False

        def connect(call_id):
            attempts.append(call_id)
            return Refused() if len(attempts) == 1 else conn

        closed = []
        session = CallSession("rtc_1", connect=connect, input_role="caller", on_line=lambda *a: None,
                              tools={}, on_close=closed.append)
        task = asyncio.create_task(session.run())
        await settle()
        attached = session._conn is conn
        conn.close()
        await task
        return attempts, attached, closed

    attempts, attached, closed = run_plain(scenario)
    assert len(attempts) == 2 and attached and closed == ["rtc_1"]


def test_opening_instructions_fit_in_an_http_header():
    agent.opening_instructions().encode("latin-1")  # a non-latin-1 character would make every call fail with 500


def run_plain(scenario):
    return asyncio.run(scenario())
