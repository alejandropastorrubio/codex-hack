import json
from types import SimpleNamespace

import pytest

from codex_hack.incidents.classify import (
    classify,
    classify_category_keywords,
    parse_people_keywords,
)
from codex_hack.incidents.models import COLOURS

from .conftest import make_report


@pytest.mark.parametrize(
    "what, category",
    [
        ("ไฟไหม้ครับ! ห้องแถวไฟไหม้ ควันดำเต็มไปหมดเลยครับ", "fire"),
        ("ตึกแถวไฟไหม้ค่ะ ควันเยอะมาก", "fire"),
        ("ได้กลิ่นแก๊สแรงมากครับ ถังแก๊สร้านก๋วยเตี๋ยวรั่ว", "hazard"),
        ("มีคนติดอยู่ในลิฟต์", "rescue"),
        ("แมวขึ้นต้นไม้ลงไม่ได้", "other"),
    ],
)
def test_keyword_categories(what, category):
    assert classify_category_keywords(what) == category


def test_colours_are_fixed():
    assert COLOURS == {"fire": "red", "hazard": "yellow", "rescue": "blue", "other": "grey"}


def test_caller_reports_a_trapped_person():
    trapped, injured, detail = parse_people_keywords("มีค่ะ! มีคุณยายติดอยู่ชั้นสอง ลงมาไม่ได้ค่ะ")
    assert trapped == 1  # "สอง" is the floor, not a count
    assert injured is None
    assert "ชั้นสอง" in detail
    assert "คุณยาย" in detail


def test_caller_is_unsure():
    assert parse_people_keywords("ไม่แน่ใจครับ เห็นคนวิ่งออกมาหลายคน") == (None, None, "")


def test_caller_says_nobody():
    assert parse_people_keywords("ไม่มีครับ คนออกมาหมดแล้ว")[:2] == (0, 0)


def test_no_answer_is_unknown():
    assert parse_people_keywords("") == (None, None, "")


def test_stated_count():
    trapped, injured, _ = parse_people_keywords("มีคนติดอยู่สามคน ไม่มีใครเจ็บ")
    assert (trapped, injured) == (3, 0)


def _fake_client(payload=None, error=None):
    def create(**kwargs):
        if error:
            raise error
        return SimpleNamespace(output_text=json.dumps(payload))

    return SimpleNamespace(responses=SimpleNamespace(create=create))


def test_model_result_is_used_when_available():
    report = make_report("m1", "ตึกแถวไฟไหม้", "แยกคลองเตย", people="มีคุณยายติดอยู่ชั้นสอง")
    client = _fake_client({"category": "fire", "trapped": 1, "injured": None, "people_detail": "คุณยาย ชั้นสอง"})
    result = classify(report, client=client)
    assert result.source == "model"
    assert (result.category, result.trapped, result.injured) == ("fire", 1, None)


def test_falls_back_when_model_fails():
    report = make_report("m2", "ได้กลิ่นแก๊สแรงมาก ถังแก๊สร้านก๋วยเตี๋ยวรั่ว", "ตลาดนัดจตุจักร", people="ไม่มีครับ")
    result = classify(report, client=_fake_client(error=TimeoutError("slow wifi")))
    assert result.source == "fallback"
    assert result.category == "hazard"


def test_falls_back_on_bad_model_output():
    report = make_report("m3", "ไฟไหม้", "สนามหลวง")
    result = classify(report, client=_fake_client({"category": "explosion", "trapped": None, "injured": None, "people_detail": ""}))
    assert result.source == "fallback"
    assert result.category == "fire"


def test_falls_back_without_api_key():
    report = make_report("m4", "ไฟไหม้", "สนามหลวง")
    assert classify(report, client=None).source == "fallback"
