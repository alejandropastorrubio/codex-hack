import asyncio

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


def test_new_incident_dispatches_first_agency():
    async def scenario(flow):
        flow.on_duty("police", "Somchai")
        call = await flow.caller()
        flow.connector.conns[call].push(
            ev("input_audio_buffer.committed", item_id="c1"),
            ev("conversation.item.input_audio_transcription.completed", item_id="c1", transcript="Asok is flooded."),
        )
        await settle()
        output = await flow.tool(call, "report_incident", FLOOD)
        return flow.store.get("INC-1"), output

    incident, output = run(scenario)
    assert output["status"] == "dispatched" and output["incident_id"] == "INC-1"
    assert "Police" in output["instruction"]
    assert "Do not repeat what they told you." in output["instruction"]
    assert "Asok" not in output["instruction"]  # no read-back
    assert [(a.agency, a.status) for a in incident.assignments] == [("police", "ringing")]
    assert incident.reports[0].transcript[0].text == "Asok is flooded."


def test_no_unit_when_nobody_is_on_duty():
    async def scenario(flow):
        call = await flow.caller()
        return await flow.tool(call, "report_incident", FLOOD), flow.store.get("INC-1")

    output, incident = run(scenario)
    assert output["status"] == "no_unit"
    assert "dispatcher will follow up" in output["instruction"]
    assert incident.assignments[0].status == "no_unit"


def test_second_caller_sees_open_incidents_and_links():
    async def scenario(flow):
        flow.on_duty("police", "Somchai")
        first = await flow.caller()
        await flow.tool(first, "report_incident", FLOOD)
        await flow.answer("INC-1", "police", "Somchai")
        briefing = flow.last_call_id()
        second = await flow.caller()
        instructions = flow.fake.realtime.calls.requests[-1]["session"]["instructions"]
        output = await flow.tool(second, "report_incident", TRAPPED)
        return flow, instructions, output, briefing

    flow, instructions, output, briefing = run(scenario)
    incident = flow.store.get("INC-1")
    assert "INC-1: flood at Asok junction, Sukhumvit" in instructions
    assert "without asking the caller" in instructions and "Are you calling about" not in instructions
    assert output["status"] == "linked"
    assert len(incident.reports) == 2
    assert [a.agency for a in incident.assignments] == ["police"]  # not dispatched again
    assert "elderly woman" in incident.summary
    assert any(m.startswith("New report") and "elderly woman" in m for m in flow.system_messages(briefing))


def test_first_caller_has_no_open_incident_list():
    async def scenario(flow):
        await flow.caller()
        return flow.fake.realtime.calls.requests[-1]["session"]

    session = run(scenario)
    assert "Open incidents" not in session["instructions"]
    assert session["tools"][0]["name"] == "report_incident"


def test_repeated_report_on_the_same_call_updates():
    async def scenario(flow):
        call = await flow.caller()
        await flow.tool(call, "report_incident", FLOOD)
        output = await flow.tool(call, "report_incident", {**FLOOD, "summary": "Water now waist-high."})
        return output, flow.store

    output, store = run(scenario)
    assert output["status"] == "updated"
    assert len(store.incidents) == 1
    assert store.get("INC-1").summary == "Water now waist-high."
    assert "Acknowledge in a word or two" in output["instruction"]


def test_reporting_caller_corrects_the_location():
    async def scenario(flow):
        flow.on_duty("police", "Somchai")
        call = await flow.caller()
        await flow.tool(call, "report_incident", FLOOD)
        await flow.answer("INC-1", "police", "Somchai")
        briefing = flow.last_call_id()
        await flow.tool(call, "report_incident", {**FLOOD, "location": "Asok Montri Road, soi 21"})
        return flow, briefing

    flow, briefing = run(scenario)
    incident = flow.store.get("INC-1")
    assert len(flow.store.incidents) == 1
    assert incident.location == "Asok Montri Road, soi 21"
    assert [a.agency for a in incident.assignments] == ["police"]  # not dispatched again
    assert "Location corrected by the caller: Asok Montri Road, soi 21. Tell the responder now." in (
        flow.system_messages(briefing)
    )


def test_same_location_is_not_a_correction():
    async def scenario(flow):
        flow.on_duty("police", "Somchai")
        call = await flow.caller()
        await flow.tool(call, "report_incident", FLOOD)
        await flow.answer("INC-1", "police", "Somchai")
        briefing = flow.last_call_id()
        await flow.tool(call, "report_incident", {**FLOOD, "location": "asok junction, sukhumvit "})
        return flow, briefing

    flow, briefing = run(scenario)
    assert flow.store.get("INC-1").location == "Asok junction, Sukhumvit"
    assert not any(m.startswith("Location corrected") for m in flow.system_messages(briefing))


def test_linked_caller_cannot_move_the_incident():
    async def scenario(flow):
        flow.on_duty("police", "Somchai")
        first = await flow.caller()
        await flow.tool(first, "report_incident", FLOOD)
        second = await flow.caller()
        linked = await flow.tool(second, "report_incident", TRAPPED)
        await flow.tool(second, "report_incident", {**TRAPPED, "location": "Somewhere else"})
        return flow.store.get("INC-1"), linked

    incident, linked = run(scenario)
    assert incident.location == "Asok junction, Sukhumvit"
    assert "already reported" in linked["instruction"] and "Do not repeat what they told you." in linked["instruction"]


def test_invalid_arguments_are_returned_to_the_agent():
    async def scenario(flow):
        call = await flow.caller()
        return await flow.tool(call, "report_incident", {**FLOOD, "incident_type": "volcano"})

    assert "error" in run(scenario)
