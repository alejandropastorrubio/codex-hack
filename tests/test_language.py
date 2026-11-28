"""English, Thai and bilingual modes (codex_hack.language). English stays the default for the live demo."""

import pytest
from fastapi.testclient import TestClient

from codex_hack import agent, language
from codex_hack.briefing import briefing_instructions
from codex_hack.incidents import IncidentStore
from codex_hack.server import create_app
from tests.fakes import OFFER, FakeClient, FakeConnector

SDP = {"Content-Type": "application/sdp"}


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    monkeypatch.delenv("FLOODLINK_LANGUAGE", raising=False)
    monkeypatch.delenv("TRANSCRIBE_MODEL", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-a-real-key")


# --- choosing the mode -----------------------------------------------------------

def test_default_is_english():
    assert language.mode() == "en"


def test_env_sets_the_mode(monkeypatch):
    monkeypatch.setenv("FLOODLINK_LANGUAGE", "TH")
    assert language.mode() == "th"


def test_page_override_beats_env(monkeypatch):
    monkeypatch.setenv("FLOODLINK_LANGUAGE", "th")
    assert language.mode("both") == "both"


def test_bad_values_fall_back(monkeypatch, caplog):
    monkeypatch.setenv("FLOODLINK_LANGUAGE", "klingon")
    assert language.mode("fr") == "en"
    assert "not one of" in caplog.text


# --- intake agent ------------------------------------------------------------------

def test_english_mode_is_unchanged():
    text = agent.intake_instructions()
    assert "Always speak English, whatever language or accent you hear." in text
    assert "ค่ะ" not in text
    assert agent.opening_instructions() == f'Say exactly: "{agent.GREETING}"'


def test_thai_mode_intake():
    text = agent.intake_instructions(lang="th")
    assert "Speak Thai." in text and "Speak English." not in text
    assert "ค่ะ" in text                                     # polite female call-taker
    assert "Write every report_incident field in English" in text
    assert "แยกอโศก (Asok junction)" in text
    assert language.GREETING_TH in agent.opening_instructions("th")


def test_both_mode_follows_the_caller():
    text = agent.intake_instructions(lang="both")
    assert "Answer in the language the caller speaks" in text
    greeting = agent.opening_instructions("both")
    assert language.GREETING_EN in greeting and language.GREETING_TH in greeting


def test_linking_question_still_listed_in_thai_mode():
    text = agent.intake_instructions([{"id": "INC-1", "type": "flood", "location": "Asok junction",
                                       "summary": "Knee-high water.", "reports": 1}], lang="th")
    assert "INC-1: flood at Asok junction" in text
    assert "same_incident_id" in text


@pytest.mark.parametrize("lang, languages", [("en", ["en"]), ("th", ["th"]), ("both", ["th", "en"])])
def test_live_transcription_languages_and_thai_keywords(lang, languages):
    t = agent.transcription_config(lang)
    assert t["languages"] == languages
    assert "Sukhumvit" in t["keywords"]
    assert ("อโศก" in t["keywords"]) == (lang != "en")


@pytest.mark.parametrize("lang, expected", [
    ("en", {"model": "gpt-4o-transcribe", "language": "en"}),
    ("th", {"model": "gpt-4o-transcribe", "language": "th"}),
    ("both", {"model": "gpt-4o-transcribe"}),
])
def test_single_language_transcription_models(monkeypatch, lang, expected):
    monkeypatch.setenv("TRANSCRIBE_MODEL", "gpt-4o-transcribe")
    assert agent.transcription_config(lang) == expected


# --- briefing agent ------------------------------------------------------------------

def _incident():
    store = IncidentStore()
    return store.create(call_id="rtc_1", type="flood", location="แยกอโศก (Asok junction)",
                        summary="Road flooded knee-high.", injuries="none")


def test_english_briefing_is_unchanged():
    text = briefing_instructions(_incident(), "police")
    assert "Always speak English, whatever language or accent you hear, in short, urgent sentences." in text
    assert language.NO_INFO_EN in text


def test_thai_briefing():
    text = briefing_instructions(_incident(), "police", lang="th")
    assert "Speak Thai" in text and "Speak English" not in text
    assert language.NO_INFO_TH in text
    assert "แยกอโศก (Asok junction)" in text  # facts keep the place name as given


def test_bilingual_briefing_has_both_fallbacks():
    text = briefing_instructions(_incident(), "rescue", lang="both")
    assert language.NO_INFO_EN in text and language.NO_INFO_TH in text


# --- server: ?lang= on the call page ---------------------------------------------------

def test_call_page_can_ask_for_thai():
    fake = FakeClient()
    client = TestClient(create_app(fake, connect=FakeConnector()))
    response = client.post("/api/call?lang=th", content=OFFER, headers=SDP)
    assert response.status_code == 200
    from urllib.parse import unquote

    header = response.headers["x-opening-instructions"]
    assert header.isascii()                               # Latin-1 safe on the wire
    assert language.GREETING_TH in unquote(header)        # web/voice.js decodes it
    session = fake.realtime.calls.requests[0]["session"]
    assert "Speak Thai." in session["instructions"]
    assert session["audio"]["input"]["transcription"]["languages"] == ["th"]


def test_call_without_lang_stays_english():
    fake = FakeClient()
    client = TestClient(create_app(fake, connect=FakeConnector()))
    client.post("/api/call", content=OFFER, headers=SDP)
    assert "Always speak English, whatever language or accent you hear." in fake.realtime.calls.requests[0]["session"]["instructions"]
