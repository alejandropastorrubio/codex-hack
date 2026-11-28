"""Regression tests for docs/live-test-findings.md (live test of the Asok flow, 28 Nov 2026)."""

import asyncio

from codex_hack import agent, language
from codex_hack.briefing import REQUEST_AGENCY_TOOL, briefing_instructions
from codex_hack.events import Broadcaster
from codex_hack.incidents import IncidentStore
from tests.flow import FLOOD, TRAPPED, Flow


def run(scenario):
    async def wrapper():
        flow = Flow()
        try:
            return await scenario(flow)
        finally:
            await flow.close()

    return asyncio.run(wrapper())


# 1. A linked report must not erase what earlier callers said ----------------------

def test_linked_report_keeps_the_first_callers_details_for_the_briefing():
    async def scenario(flow):
        flow.on_duty("police", "Somchai")
        first = await flow.caller()
        await flow.tool(first, "report_incident", FLOOD)
        second = await flow.caller()
        await flow.tool(second, "report_incident", TRAPPED)
        return flow.store.get("INC-1")

    incident = run(scenario)
    assert incident.summary == TRAPPED["summary"]                # the card shows the newest (design decision 4)
    assert [r.summary for r in incident.reports] == [FLOOD["summary"], TRAPPED["summary"]]
    facts = briefing_instructions(incident, "police")
    assert "knee-high" in facts                                  # caller 1's depth survives the link
    assert "Elderly woman trapped in car" in facts


def test_callback_only_update_keeps_each_callers_report():
    async def scenario(flow):
        call = await flow.caller()
        await flow.tool(call, "report_incident", {**FLOOD, "callback_number": None})
        await flow.tool(call, "report_incident", {**FLOOD, "callback_number": "0811111111"})
        return flow.store.get("INC-1")

    incident = run(scenario)
    assert len(incident.reports) == 1
    assert incident.reports[0].summary == FLOOD["summary"]
    assert incident.callback_numbers == ["0811111111"]


# 3. The caller's name is asked and kept with their report ------------------------------

def test_intake_asks_for_the_name():
    text = agent.intake_instructions()
    assert "The caller's name and a callback number." in text
    assert "caller_name" in agent.REPORT_INCIDENT_TOOL["parameters"]["properties"]


def test_name_is_stored_on_the_report_and_in_the_briefing():
    async def scenario(flow):
        first = await flow.caller()
        await flow.tool(first, "report_incident", FLOOD)
        await flow.tool(first, "report_incident", {**FLOOD, "caller_name": "Somsri"})
        second = await flow.caller()
        await flow.tool(second, "report_incident", {**TRAPPED, "caller_name": "Malee"})
        return flow.store.get("INC-1")

    incident = run(scenario)
    assert [r.caller_name for r in incident.reports] == ["Somsri", "Malee"]
    facts = briefing_instructions(incident, "police")
    assert "Caller 1 (Somsri):" in facts and "Caller 2 (Malee):" in facts


# 2. Escalation needs a confirmed yes ----------------------------------------------------

def test_briefing_confirms_the_agency_before_escalating():
    store = IncidentStore()
    incident = store.create(call_id="rtc_1", type="flood", location="Asok", summary="Flooded", injuries="none")
    text = briefing_instructions(incident, "police")
    assert 'first ask "To confirm: you want <agency>, for <reason>?" and wait for their yes' in text
    assert "If they say no, do not call it." in text
    assert "only after you asked the responder to confirm" in REQUEST_AGENCY_TOOL["description"]


# 5. No filler lines --------------------------------------------------------------------

def test_both_agents_are_told_not_to_narrate():
    store = IncidentStore()
    incident = store.create(call_id="rtc_1", type="flood", location="Asok", summary="Flooded", injuries="none")
    rule = "Never describe what you are about to do"
    assert rule in agent.intake_instructions()
    assert rule in agent.intake_instructions(lang="th")
    assert rule in briefing_instructions(incident, "police")


# 4. Short transcription keyword list --------------------------------------------------

def test_keyword_list_is_short_and_has_no_unused_districts():
    for lang in ("en", "th", "both"):
        words = agent.transcription_config(lang).get("keywords", [])
        assert "Phaya Thai" not in words and "พญาไท" not in words
        assert "Asok" in words and "Sukhumvit" in words
    assert len(language.KEYWORDS_EN) <= 10


# 6. Re-ring only when the ringing card changes ---------------------------------------

def test_transcript_lines_do_not_re_ring_but_card_changes_do():
    broadcaster = Broadcaster(keepalive_s=0.05)
    store = IncidentStore(publish=broadcaster.publish_incident)
    broadcaster.store = store
    police = broadcaster.subscribe("officer", "police", "Somchai")
    incident = store.create(call_id="rtc_a", type="flood", location="Asok", summary="Flooded", injuries="none")
    store.add_assignment(incident.id, "police", "ringing")

    def rings():
        out = []
        while not police.queue.empty():
            event = police.queue.get_nowait()
            if event["type"] == "ring":
                out.append(event)
        return out

    assert len(rings()) == 1
    for n in range(5):
        store.append_line("rtc_a", "caller", f"line {n}", f"item{n}")
    assert rings() == []                                         # transcript lines: no re-ring
    store.link_report(incident.id, call_id="rtc_b", summary="Woman stuck in car", injuries="One trapped")
    assert len(rings()) == 1                                     # second report: the card changes
