import asyncio

from tests.flow import FLOOD, TRAPPED, Flow


def run(scenario):
    async def wrapper():
        flow = Flow()
        try:
            return await scenario(flow)
        finally:
            await flow.close()

    return asyncio.run(wrapper())


def test_accept_reaches_connected_callers_only():
    async def scenario(flow):
        flow.on_duty("police", "Somchai")
        flow.on_duty("rescue", "Niran")
        first = await flow.caller()
        await flow.tool(first, "report_incident", FLOOD)
        second = await flow.caller()
        await flow.tool(second, "report_incident", TRAPPED)
        await flow.hang_up(first)
        await flow.answer("INC-1", "police", "Somchai")
        police = flow.last_call_id()
        await flow.tool(police, "request_agency", {"agency": "rescue", "reason": "rescue boat"})
        await flow.answer("INC-1", "rescue", "Niran")
        rescue = flow.last_call_id()
        await flow.tool(rescue, "record_response", {"decision": "accept", "eta_minutes": 5})
        return flow, first, second

    flow, first, second = run(scenario)
    assert flow.store.get("INC-1").reports[0].connected is False
    assert not any(m.startswith("Dispatch update") for m in flow.system_messages(first))
    updates = [m for m in flow.system_messages(second) if m.startswith("Dispatch update")]
    assert updates == [
        "Dispatch update: Rescue center (199) accepted. Niran is on the way and will arrive in about 5 minutes. "
        "Tell the caller now."
    ]


def test_decline_tells_callers_another_unit_is_arranged():
    async def scenario(flow):
        flow.on_duty("police", "Somchai")
        call = await flow.caller()
        await flow.tool(call, "report_incident", FLOOD)
        await flow.answer("INC-1", "police", "Somchai")
        await flow.tool(flow.last_call_id(), "record_response", {"decision": "decline", "reason": "busy"})
        return flow.system_messages(call)

    messages = run(scenario)
    assert any("arranging another unit" in m for m in messages)
