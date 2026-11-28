import asyncio
import json

from codex_hack.sideband import CallSession
from tests.fakes import FakeConn, ev, settle


def start(tools=None):
    conn = FakeConn()
    lines, closed = [], []
    session = CallSession(
        "rtc_test", connect=lambda call_id: conn, input_role="caller",
        on_line=lambda call_id, role, text, item_id: lines.append((role, text, item_id)),
        tools=tools or {}, on_close=closed.append,
    )
    return session, conn, lines, closed


def test_transcript_lines_keep_turn_order():
    async def scenario():
        session, conn, lines, closed = start()
        task = asyncio.create_task(session.run())
        conn.push(
            ev("response.output_audio_transcript.delta", item_id="a1", delta="Bangkok"),
            ev("response.output_audio_transcript.done", item_id="a1", transcript="Bangkok emergency line, what is your emergency?"),
            ev("input_audio_buffer.committed", item_id="c1"),
            ev("response.output_audio_transcript.delta", item_id="a2", delta="Is"),
            ev("conversation.item.input_audio_transcription.completed", item_id="c1", transcript=" Asok is flooded. "),
            ev("response.output_audio_transcript.done", item_id="a2", transcript="Is anyone hurt?"),
        )
        conn.close()
        await task
        return lines, closed

    lines, closed = asyncio.run(scenario())
    first_seen = list(dict.fromkeys(item for _, _, item in lines))
    assert first_seen == ["a1", "c1", "a2"]
    assert ("caller", "Asok is flooded.", "c1") in lines
    assert closed == ["rtc_test"]


def test_tool_call_gets_output_then_response_after_done():
    async def scenario():
        calls = []

        async def report(call_id, args):
            calls.append((call_id, args))
            return {"status": "dispatched"}

        session, conn, _, _ = start({"report_incident": report})
        task = asyncio.create_task(session.run())
        conn.push(
            ev("response.created"),
            ev("response.function_call_arguments.done", name="report_incident", call_id="fc_1", arguments=json.dumps({"agency": "police"})),
        )
        await settle()
        before_done = conn.sent_types()
        conn.push(ev("response.done"))
        await settle()
        conn.close()
        await task
        return calls, before_done, conn

    calls, before_done, conn = asyncio.run(scenario())
    assert calls == [("rtc_test", {"agency": "police"})]
    assert before_done == ["conversation.item.create:function_call_output"]
    assert conn.sent_types() == ["conversation.item.create:function_call_output", "response.create"]
    assert json.loads(conn.sent[0]["item"]["output"]) == {"status": "dispatched"}
    assert conn.sent[0]["item"]["call_id"] == "fc_1"


def test_system_message_waits_for_active_response():
    async def scenario():
        session, conn, _, _ = start()
        task = asyncio.create_task(session.run())
        conn.push(ev("response.created"))
        await settle()
        delivered = await session.send_system("Dispatch update: rescue accepted, 5 minutes.")
        queued = list(conn.sent)
        conn.push(ev("response.done"))
        await settle()
        conn.close()
        await task
        after_close = await session.send_system("too late")
        return delivered, queued, conn, after_close

    delivered, queued, conn, after_close = asyncio.run(scenario())
    assert delivered is True and queued == []
    assert conn.sent_types() == ["conversation.item.create:message:system", "response.create"]
    assert "rescue accepted" in conn.sent[0]["item"]["content"][0]["text"]
    assert after_close is False


def test_failing_tool_still_answers_the_agent():
    async def scenario():
        async def broken(call_id, args):
            raise RuntimeError("boom")

        session, conn, _, _ = start({"report_incident": broken})
        task = asyncio.create_task(session.run())
        conn.push(ev("response.function_call_arguments.done", name="report_incident", call_id="fc_1", arguments="{"))
        await settle()
        conn.close()
        await task
        return conn

    conn = asyncio.run(scenario())
    assert "error" in json.loads(conn.sent[0]["item"]["output"])
    assert conn.sent_types()[-1] == "response.create"
