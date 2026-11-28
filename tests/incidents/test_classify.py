import json
import time
from types import SimpleNamespace

import pytest

from codex_hack.incidents.classify import (
    classify_category_keywords,
    extract,
    extract_keywords,
    parse_number,
)

from .conftest import make_report


def kw(what="", people=""):
    return extract_keywords(make_report("k", "Wat Arun", what=what, people=people))


@pytest.mark.parametrize(
    "text, category",
    [
        ("The water is rising fast", "flood"),
        ("น้ำท่วมถึงเอวแล้วค่ะ", "flood"),
        ("There is a fire and a lot of smoke", "fire"),
        ("ไฟไหม้ห้องแถว", "fire"),
        ("I can smell gas, there's a gas leak", "hazard"),
        ("There is no fire but I smell gas", "hazard"),
        ("A cat is stuck in a tree", "other"),
    ],
)
def test_categories(text, category):
    assert classify_category_keywords(text) == category


# --- people trapped / injured -----------------------------------------------

def test_demo_caller_a():
    e = kw("The water is rising fast. The ground floor is flooded.",
           "Three people are trapped upstairs, including an elderly woman.")
    assert (e.category, e.trapped, e.injured) == ("flood", 3, None)
    assert e.vulnerability == ("older_adult",)
    assert e.immediate_danger
    assert e.water_level and "ground floor" in e.water_level


def test_demo_caller_b():
    e = kw("The main road is flooded and blocked. Cars can't get in.", "I can see three people upstairs at the window.")
    assert (e.trapped, e.access) == (3, "blocked")
    assert any(ev.field == "access" for ev in e.evidence)


@pytest.mark.parametrize(
    "people, trapped, injured",
    [
        ("No one is trapped, we are all on the second floor and safe.", 0, None),
        ("Two people are trapped, one person is injured.", 2, 1),
        ("One is injured, two are trapped upstairs", 2, 1),
        ("My grandmother is stuck on the 2nd floor", 1, None),
        ("Room 305, two people trapped", 2, None),
        ("I think someone is trapped", None, None),
        ("Several people are trapped", None, None),
        ("Twelve people are stuck on the roof", 12, None),
        ("not sure", None, None),
        ("No", 0, 0),
        ("", None, None),
        ("มีคุณยายติดอยู่ชั้นสอง ลงมาไม่ได้ค่ะ", 1, None),
        ("มีคนติดอยู่สิบสองคน", 12, None),
        ("มีคนติดอยู่ยี่สิบคน", 20, None),
        ("น่าจะมีคนติดอยู่", None, None),
        ("ไม่มีใครติด ทุกคนออกมาแล้ว", 0, None),
        ("ห้อง 305 คนติดอยู่", None, None),
    ],
)
def test_people_counts(people, trapped, injured):
    e = kw("Flooding here.", people)
    assert (e.trapped, e.injured) == (trapped, injured)


def test_vague_count_is_still_urgent():
    e = kw("Flooding.", "Several people are trapped")
    assert e.trapped is None and e.immediate_danger


@pytest.mark.parametrize("token, value", [("12", 12), ("๓", 3), ("three", 3), ("สิบสอง", 12), ("ยี่สิบเอ็ด", 21), ("สาม", 3), ("ยี่", None)])
def test_parse_number(token, value):
    assert parse_number(token) == value


# --- model path ---------------------------------------------------------------

def _client(payload=None, error=None, delay=0.0):
    def create(**kwargs):
        if delay:
            time.sleep(delay)
        if error:
            raise error
        return SimpleNamespace(output_text=json.dumps(payload))

    return SimpleNamespace(responses=SimpleNamespace(create=create))


GOOD = {
    "category": "flood", "trapped": 3, "injured": None, "vulnerability": ["older_adult"], "access": "unknown",
    "water_level": None, "immediate_danger": True,
    "evidence": [{"field": "people_reported_trapped", "quote": "Three people are trapped upstairs"},
                 {"field": "vulnerability", "quote": "a quote the caller never said"}],
}
REPORT = make_report("m", "Demo Building A", what="Water rising", people="Three people are trapped upstairs, including an elderly woman.")


def test_model_result_is_used_and_quotes_are_checked():
    e = extract(REPORT, client=_client(GOOD))
    assert e.source == "model"
    assert (e.category, e.trapped) == ("flood", 3)
    assert [ev.quote for ev in e.evidence] == ["Three people are trapped upstairs"]


def test_model_counts_are_range_checked():
    e = extract(REPORT, client=_client(dict(GOOD, trapped=-1, injured=True)))
    assert (e.trapped, e.injured) == (None, None)


def test_falls_back_when_model_fails(caplog):
    e = extract(REPORT, client=_client(error=RuntimeError("bad model name")))
    assert e.source == "fallback" and e.trapped == 3
    assert "model extraction failed" in caplog.text


def test_falls_back_when_model_is_slow(caplog):
    start = time.monotonic()
    e = extract(REPORT, client=_client(GOOD, delay=1.0), deadline_s=0.2)
    assert e.source == "fallback"
    assert time.monotonic() - start < 0.8
    assert "longer than" in caplog.text


def test_falls_back_on_bad_category():
    assert extract(REPORT, client=_client(dict(GOOD, category="tsunami"))).source == "fallback"


def test_falls_back_without_api_key():
    assert extract(REPORT, client=None).source == "fallback"
