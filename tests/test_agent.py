from codex_hack import agent


def test_default_model(monkeypatch):
    monkeypatch.delenv("REALTIME_MODEL", raising=False)
    assert agent.session_config()["model"] == "gpt-realtime-2.1"


def test_model_override(monkeypatch):
    monkeypatch.setenv("REALTIME_MODEL", "gpt-realtime")
    assert agent.session_config()["model"] == "gpt-realtime"


def test_live_transcribe_uses_languages_and_keywords(monkeypatch):
    monkeypatch.delenv("TRANSCRIBE_MODEL", raising=False)
    transcription = agent.session_config()["audio"]["input"]["transcription"]
    assert transcription["model"] == "gpt-live-transcribe"
    assert transcription["languages"] == ["en"]
    assert "Sukhumvit" in transcription["keywords"]
    assert "language" not in transcription


def test_other_transcribe_model_uses_language(monkeypatch):
    monkeypatch.setenv("TRANSCRIBE_MODEL", "gpt-4o-transcribe")
    transcription = agent.session_config()["audio"]["input"]["transcription"]
    assert transcription == {"model": "gpt-4o-transcribe", "language": "en"}


def test_voice_and_turn_detection():
    config = agent.session_config()
    assert config["type"] == "realtime"
    assert config["audio"]["output"]["voice"] == "marin"
    assert config["audio"]["output"]["speed"] == 1.15
    assert config["audio"]["input"]["turn_detection"] == {"type": "semantic_vad"}
    assert config["audio"]["input"]["noise_reduction"] == {"type": "near_field"}


def test_opening_says_the_greeting():
    assert agent.GREETING in agent.opening_instructions()


def test_intake_cannot_choose_the_agency():
    tool = agent.REPORT_INCIDENT_TOOL["parameters"]
    assert "agency" not in tool["properties"] and "agency" not in tool["required"]
    assert "goes to the police first" in agent.intake_instructions()


def test_voice_speed_override_is_clamped(monkeypatch):
    monkeypatch.setenv("VOICE_SPEED", "1.3")
    assert agent.session_config()["audio"]["output"]["speed"] == 1.3
    monkeypatch.setenv("VOICE_SPEED", "9")
    assert agent.voice_speed() == 1.5
    monkeypatch.setenv("VOICE_SPEED", "fast")
    assert agent.voice_speed() == 1.15
