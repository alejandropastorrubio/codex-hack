import asyncio
import json

from codex_hack.events import Broadcaster
from codex_hack.incidents import IncidentStore


def setup():
    broadcaster = Broadcaster(keepalive_s=0.05)
    store = IncidentStore(publish=broadcaster.publish_incident)
    broadcaster.store = store
    return broadcaster, store


def drain(sub):
    items = []
    while not sub.queue.empty():
        items.append(sub.queue.get_nowait())
    return items


def flood(store, call_id="rtc_a"):
    return store.create(call_id=call_id, type="flood", location="Asok junction", summary="Flooded", injuries="None")


def test_dashboard_gets_snapshot_then_incidents():
    broadcaster, store = setup()
    existing = flood(store)
    dash = broadcaster.subscribe("dashboard")
    snapshot = drain(dash)[0]
    assert snapshot["type"] == "snapshot"
    assert [i["id"] for i in snapshot["incidents"]] == [existing.id]
    second = flood(store, "rtc_b")
    events = drain(dash)
    assert events[-1] == {"type": "incident", "incident": events[-1]["incident"]}
    assert events[-1]["incident"]["id"] == second.id


def test_officer_gets_only_its_agency_rings():
    broadcaster, store = setup()
    police = broadcaster.subscribe("officer", "police", "Somchai")
    rescue = broadcaster.subscribe("officer", "rescue", "Niran")
    drain(police), drain(rescue)
    incident = flood(store)
    store.add_assignment(incident.id, "police", "ringing")
    assert [e["type"] for e in drain(police)] == ["ring"]
    assert drain(rescue) == []


def test_ring_resent_on_change_and_stopped_when_taken():
    broadcaster, store = setup()
    police = broadcaster.subscribe("officer", "police", "Somchai")
    incident = flood(store)
    store.add_assignment(incident.id, "police", "ringing")
    store.link_report(incident.id, call_id="rtc_b", summary="Woman stuck in car", injuries="One trapped")
    drain(police)
    store.update_details(incident.id, summary="Water rising")
    assert drain(police)[-1]["type"] == "ring"
    store.claim(incident.id, "police", "Somchai")
    stop = drain(police)[-1]
    assert stop == {"type": "ring_stop", "incident_id": incident.id, "reason": "taken", "taken_by": "Somchai"}
    store.update_details(incident.id, summary="later change")
    assert drain(police) == []


def test_ring_stop_on_timeout():
    broadcaster, store = setup()
    rescue = broadcaster.subscribe("officer", "rescue", "Niran")
    incident = flood(store)
    store.add_assignment(incident.id, "rescue", "ringing")
    drain(rescue)
    store.update_assignment(incident.id, "rescue", status="unanswered")
    assert drain(rescue)[-1]["reason"] == "unanswered"


def test_late_officer_gets_current_rings():
    broadcaster, store = setup()
    incident = flood(store)
    store.add_assignment(incident.id, "rescue", "ringing")
    rescue = broadcaster.subscribe("officer", "rescue", "Niran")
    assert [e["type"] for e in drain(rescue)] == ["hello", "ring"]


def test_duty_roster_follows_open_streams():
    async def scenario():
        broadcaster, _ = setup()
        dash = broadcaster.subscribe("dashboard")
        officer = broadcaster.subscribe("officer", "police", "Somchai")
        assert broadcaster.on_duty("police") == 1
        joined = [e for e in drain(dash) if e["type"] == "duty"][-1]
        assert joined["responders"] == [{"name": "Somchai", "agency": "police"}]
        stream = broadcaster.stream(officer)
        first = await stream.__anext__()
        assert json.loads(first.removeprefix("data: "))["type"] == "hello"
        await stream.aclose()  # client went away
        left = [e for e in drain(dash) if e["type"] == "duty"][-1]
        assert left["responders"] == []
        assert broadcaster.on_duty("police") == 0

    asyncio.run(scenario())


def test_stream_sends_keepalive_when_idle():
    async def scenario():
        broadcaster, _ = setup()
        dash = broadcaster.subscribe("dashboard")
        stream = broadcaster.stream(dash)
        await stream.__anext__()  # snapshot
        assert await stream.__anext__() == ": keepalive\n\n"
        await stream.aclose()

    asyncio.run(scenario())
