"""The demo flow: police passes the incident to the rescue center, a repeat caller hears it is on the way."""

import asyncio
from datetime import UTC, datetime, timedelta

from tests.flow import FLOOD, TRAPPED, Flow


def run(scenario):
    async def wrapper():
        flow = Flow()
        try:
            return await scenario(flow)
        finally:
            await flow.close()

    return asyncio.run(wrapper())


async def police_briefing(flow):
    flow.on_duty("police", "Somchai")
    flow.on_duty("rescue", "Niran")
    caller = await flow.caller()
    await flow.tool(caller, "report_incident", FLOOD)
    await flow.answer("INC-1", "police", "Somchai")
    return caller, flow.last_call_id()


def test_police_hands_over_and_is_not_rung_again():
    async def scenario(flow):
        caller, police = await police_briefing(flow)
        output = await flow.tool(police, "request_agency", {"agency": "rescue", "reason": "needs a boat", "hand_over": True})
        late = await flow.tool(police, "record_response", {"decision": "decline", "reason": "rescue has it"})
        await flow.hang_up(police)
        return flow, caller, output, late

    flow, caller, output, late = run(scenario)
    incident = flow.store.get("INC-1")
    police, rescue = incident.assignment("police"), incident.assignment("rescue")
    assert output["handed_over"] is True and "has the incident now" in output["instruction"]
    assert (police.status, police.handed_to) == ("handed_over", "rescue")
    assert rescue.status == "ringing" and rescue.requested_by["name"] == "Somchai"
    assert late["recorded"] is False  # a late decline after the handover changes nothing
    assert not any(m.startswith("Dispatch update") for m in flow.system_messages(caller))


def test_hang_up_after_requesting_an_agency_is_a_handover():
    async def scenario(flow):
        _, police = await police_briefing(flow)
        await flow.tool(police, "request_agency", {"agency": "rescue", "reason": "needs a boat"})
        assert flow.store.get("INC-1").assignment("police").status == "in_briefing"
        await flow.hang_up(police)
        return flow.store.get("INC-1").assignment("police")

    police = run(scenario)
    assert (police.status, police.handed_to) == ("handed_over", "rescue")


def test_rescue_briefing_says_police_passed_it_on():
    async def scenario(flow):
        _, police = await police_briefing(flow)
        await flow.tool(police, "request_agency", {"agency": "rescue", "reason": "needs a boat", "hand_over": True})
        await flow.answer("INC-1", "rescue", "Niran")
        return flow.fake.realtime.calls.requests[-1]["session"]["instructions"]

    instructions = run(scenario)
    assert "Somchai from Police (191) passed this incident to you, and why." in instructions


def test_repeat_caller_hears_the_unit_on_the_way_and_police_is_not_rung():
    async def scenario(flow):
        _, police = await police_briefing(flow)
        await flow.tool(police, "request_agency", {"agency": "rescue", "reason": "needs a boat", "hand_over": True})
        await flow.hang_up(police)
        await flow.answer("INC-1", "rescue", "Niran")
        rescue = flow.last_call_id()
        await flow.tool(rescue, "record_response", {"decision": "accept", "eta_minutes": 5})
        await flow.hang_up(rescue)
        two_minutes_ago = (datetime.now(UTC) - timedelta(minutes=2, seconds=5)).isoformat(timespec="seconds")
        flow.store.update_assignment("INC-1", "rescue", accepted_at=two_minutes_ago)
        second = await flow.caller()
        output = await flow.tool(second, "report_incident", TRAPPED)
        return flow, output

    flow, output = run(scenario)
    incident = flow.store.get("INC-1")
    assert output["status"] == "linked"
    assert "Niran from Rescue center (199) is already on the way and should arrive in about 3 minutes" in (
        output["instruction"]
    )
    assert [(a.agency, a.status) for a in incident.assignments] == [("police", "handed_over"), ("rescue", "accepted")]
    assert len(incident.reports) == 2


def test_repeat_caller_before_anyone_accepts_hears_help_is_arranged():
    async def scenario(flow):
        await police_briefing(flow)
        second = await flow.caller()
        return await flow.tool(second, "report_incident", TRAPPED)

    output = run(scenario)
    assert "help is already being arranged" in output["instruction"]


def test_trapped_person_still_goes_to_police_first():
    async def scenario(flow):
        flow.on_duty("police", "Somchai")
        flow.on_duty("rescue", "Niran")
        caller = await flow.caller()
        output = await flow.tool(caller, "report_incident", {**TRAPPED, "same_incident_id": None, "agency": "rescue"})
        return flow.store.get("INC-1"), output

    incident, output = run(scenario)
    assert output["agency"] == "Police (191)"
    assert [(a.agency, a.status) for a in incident.assignments] == [("police", "ringing")]


def test_police_briefing_recommends_the_rescue_center_and_rescue_does_not():
    async def scenario(flow):
        _, police = await police_briefing(flow)
        police_instructions = flow.fake.realtime.calls.requests[-1]["session"]["instructions"]
        await flow.tool(police, "request_agency", {"agency": "rescue", "reason": "needs a boat", "hand_over": True})
        await flow.answer("INC-1", "rescue", "Niran")
        return police_instructions, flow.fake.realtime.calls.requests[-1]["session"]["instructions"]

    police, rescue = run(scenario)
    assert "Do you take it, or shall I pass it to the rescue center?" in police
    assert "pass it to the rescue center?" not in rescue
    assert "End by asking whether they accept and how many minutes until they arrive." in rescue
