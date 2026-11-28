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


def test_name_only_update_keeps_the_callers_report():
    async def scenario(flow):
        call = await flow.caller()
        await flow.tool(call, "report_incident", FLOOD)
        await flow.tool(call, "report_incident", {**FLOOD, "caller_name": "Somsri"})
        return flow.store.get("INC-1")

    incident = run(scenario)
    assert len(incident.reports) == 1
    assert incident.reports[0].summary == FLOOD["summary"]
    assert incident.reports[0].caller_name == "Somsri"


# 3. The caller's name is kept and used; asked only if the caller did not give it ------------------------------

def test_intake_asks_for_the_name_only_if_not_given():
    text = agent.intake_instructions()
    assert "4. The caller's name." not in text
    assert "Only if they have not given it, ask for it once" in text
    assert "callback" not in text                                  # dropped for speed (review-fixes)
    assert "callback_number" not in agent.REPORT_INCIDENT_TOOL["parameters"]["properties"]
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


# 2. Escalation: superseded by the "police first, hand over" flow (review-fixes) ---------------
# The team chose speed over a confirmation question: the responder's request is acted on at once,
# and the server still records who asked and why.

def test_briefing_acts_on_a_request_without_a_confirmation_question():
    store = IncidentStore()
    incident = store.create(call_id="rtc_1", type="flood", location="Asok", summary="Flooded", injuries="none")
    text = briefing_instructions(incident, "police")
    assert "Never ask the responder to confirm a request first." in text
    assert "To confirm" not in text
    assert "Do not ask the responder to confirm first." in REQUEST_AGENCY_TOOL["description"]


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
