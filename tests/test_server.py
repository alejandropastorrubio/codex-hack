import pytest
from fastapi.testclient import TestClient

from codex_hack.server import create_app
from tests.fakes import ANSWER, OFFER, FakeClient, FakeConnector

SECRET = "sk-test-SENTINEL-not-a-real-key-123456"
SDP = {"Content-Type": "application/sdp"}


@pytest.fixture(autouse=True)
def sentinel_key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", SECRET)


def make(fail: bool = False):
    fake = FakeClient()
    fake.realtime.calls.fail = fail
    return fake, TestClient(create_app(fake, connect=FakeConnector()))


def test_sdp_round_trip():
    fake, client = make()
    response = client.post("/api/call", content=OFFER, headers=SDP)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/sdp")
    assert response.text == ANSWER
    assert "Bangkok emergency line" in response.headers["x-opening-instructions"]
    sent = fake.realtime.calls.requests[0]
    assert sent["sdp"] == OFFER
    assert sent["session"]["type"] == "realtime"


def test_reset_clears_incidents():
    _, client = make()
    store = client.app.state.store
    store.create(call_id="call_1", type="flood", location="Asok junction", summary="Flooded.", injuries="none")
    assert store.incidents
    response = client.post("/api/reset")
    assert response.status_code == 200 and response.json() == {"reset": True, "hung_up": 0}
    assert not store.incidents
    incident = store.create(call_id="call_2", type="flood", location="Asok junction", summary="Flooded.", injuries="none")
    assert incident.id == "INC-1"


def test_reset_hangs_up_open_calls_so_the_next_call_starts_fresh():
    from codex_hack import agent

    fake, client = make()
    store, sessions = client.app.state.store, client.app.state.sessions
    store.create(call_id="rtc_old", type="flood", location="Asok junction", summary="Flooded.", injuries="none")
    sessions["rtc_old"] = object()  # a call still on the line when the presenter restarts
    response = client.post("/api/reset")
    assert response.json() == {"reset": True, "hung_up": 1}
    assert fake.realtime.calls.hung_up == ["rtc_old"] and not sessions
    client.post("/api/call", content=OFFER, headers=SDP)
    # The next caller's agent gets no open incidents, so it never says the flood was already reported.
    assert fake.realtime.calls.requests[-1]["session"]["instructions"] == agent.intake_instructions(None)


def test_empty_offer_is_rejected():
    _, client = make()
    assert client.post("/api/call", content="  ", headers=SDP).status_code == 400


def test_upstream_error_returns_502():
    _, client = make(fail=True)
    response = client.post("/api/call", content=OFFER, headers=SDP)
    assert response.status_code == 502
    assert "could not set up the call" in response.json()["error"]


def test_browser_never_receives_the_key():
    _, client = make()
    _, failing = make(fail=True)
    responses = [
        client.get("/"), client.get("/officer"), client.get("/police"), client.get("/rescue"),
        client.get("/dashboard"), client.get("/web/voice.js"),
        client.get("/health"),
        client.post("/api/call", content=OFFER, headers=SDP),
        failing.post("/api/call", content=OFFER, headers=SDP),
        failing.post("/api/officer/call?incident=INC-1&agency=police&name=X", content=OFFER, headers=SDP),
    ]
    for response in responses:
        assert SECRET not in response.text
        assert SECRET not in str(response.headers)


def test_pages_are_served():
    _, client = make()
    for path in ("/", "/officer", "/police", "/rescue", "/dashboard", "/web/voice.js"):
        assert client.get(path).status_code == 200, path
    assert client.get("/police").text == client.get("/officer").text
    for gone in ("/fire", "/ambulance"):
        assert client.get(gone).status_code == 404, gone


def test_officer_stream_needs_name_and_agency():
    _, client = make()
    assert client.get("/api/events?role=officer&agency=navy&name=X").status_code == 400
    assert client.get("/api/events?role=officer&agency=police").status_code == 400


def test_health_reports_model(monkeypatch):
    monkeypatch.delenv("REALTIME_MODEL", raising=False)
    _, client = make()
    assert client.get("/health").json()["model"] == "gpt-realtime-2.1"
