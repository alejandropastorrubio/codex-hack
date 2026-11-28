"""Classify a call report: category, people trapped or injured.

The OpenAI model is tried first. If there is no API key, or the call fails or
times out, a Thai keyword table takes over so the demo still works offline.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

from .models import CATEGORIES, CallReport, Category, Classification, Count

MODEL_TIMEOUT_S = 2.5
DEFAULT_MODEL = "gpt-5.4-mini"

# --- Keyword fallback -------------------------------------------------------

# Checked in this order, so "gas leak caught fire" is a fire.
CATEGORY_KEYWORDS: list[tuple[Category, tuple[str, ...]]] = [
    ("fire", ("ไฟไหม้", "เพลิงไหม้", "ไฟลุก", "ไหม้", "ควัน", "fire", "smoke", "burning")),
    ("hazard", ("แก๊ส", "ก๊าซ", "สารเคมี", "รั่ว", "กลิ่นเหม็น", "gas", "chemical", "leak")),
    ("rescue", ("ติดอยู่", "ติดค้าง", "จมน้ำ", "ตกน้ำ", "รถชน", "อุบัติเหตุ", "trapped", "drowning", "crash", "accident")),
]

UNSURE = ("ไม่แน่ใจ", "ไม่ทราบ", "ไม่รู้", "not sure", "don't know", "unsure")
NEGATIVE_START = ("ไม่มี", "no ", "no,", "nobody", "none", "no one")
TRAPPED_WORDS = ("ติดอยู่", "ติดค้าง", "ติดข้างใน", "ออกมาไม่ได้", "ลงมาไม่ได้", "ออกไม่ได้", "trapped", "stuck")
INJURED_WORDS = ("บาดเจ็บ", "เจ็บ", "เลือดออก", "หมดสติ", "injured", "hurt", "bleeding", "unconscious")
NEGATED_TRAPPED = ("ไม่มีใครติด", "ไม่มีคนติด", "ไม่ได้ติด", "no one trapped", "nobody trapped")
NEGATED_INJURED = ("ไม่มีใครเจ็บ", "ไม่มีคนเจ็บ", "ไม่มีใครบาดเจ็บ", "ไม่มีผู้บาดเจ็บ", "ไม่เจ็บ", "no one hurt", "nobody hurt", "no one injured", "nobody injured")

THAI_NUMBERS = {"หนึ่ง": 1, "สอง": 2, "สาม": 3, "สี่": 4, "ห้า": 5, "หก": 6, "เจ็ด": 7, "แปด": 8, "เก้า": 9, "สิบ": 10}
_NUMBER = r"(\d+|" + "|".join(THAI_NUMBERS) + r")"
COUNT_RE = re.compile(_NUMBER + r"\s*(?:คน|people|persons?)")
FLOOR_RE = re.compile(r"ชั้น(?:ที่)?\s*(?:\d+|" + "|".join(THAI_NUMBERS) + r"|บนสุด|ดาดฟ้า|ล่าง)")
WHO_WORDS = ("คุณยาย", "คุณตา", "ยาย", "ผู้สูงอายุ", "คนแก่", "เด็ก", "ทารก", "คนพิการ", "ผู้ป่วย")


def _to_int(token: str) -> int:
    return int(token) if token.isdigit() else THAI_NUMBERS[token]


def _count_near(text: str) -> int:
    """A number of people stated in the text, or 1 when none is stated."""
    match = COUNT_RE.search(text)
    return _to_int(match.group(1)) if match else 1


def _people_detail(text: str) -> str:
    parts: list[str] = []
    for word in WHO_WORDS:
        if word in text:
            parts.append(word)
            break
    floor = FLOOR_RE.search(text)
    if floor:
        parts.append(floor.group(0))
    return " ".join(parts)


def classify_category_keywords(what: str) -> Category:
    text = what.lower()
    for category, words in CATEGORY_KEYWORDS:
        if any(w in text for w in words):
            return category
    return "other"


def parse_people_keywords(people: str) -> tuple[Count, Count, str]:
    """Trapped count, injured count and a short detail. None means unknown."""
    text = people.strip().lower()
    if not text or any(u in text for u in UNSURE):
        return None, None, ""

    trapped: Count = None
    injured: Count = None
    if any(n in text for n in NEGATED_TRAPPED):
        trapped = 0
    elif any(w in text for w in TRAPPED_WORDS):
        trapped = _count_near(text)
    if any(n in text for n in NEGATED_INJURED):
        injured = 0
    elif any(w in text for w in INJURED_WORDS):
        injured = _count_near(text)

    if trapped is None and injured is None and text.startswith(NEGATIVE_START):
        return 0, 0, ""

    detail = _people_detail(people) if (trapped or injured) else ""
    return trapped, injured, detail


def classify_keywords(report: CallReport) -> Classification:
    trapped, injured, detail = parse_people_keywords(report.people)
    return Classification(
        category=classify_category_keywords(report.what),
        trapped=trapped,
        injured=injured,
        people_detail=detail,
        source="fallback",
    )


# --- OpenAI model -----------------------------------------------------------

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": list(CATEGORIES)},
        "trapped": {"type": ["integer", "null"]},
        "injured": {"type": ["integer", "null"]},
        "people_detail": {"type": "string"},
    },
    "required": ["category", "trapped", "injured", "people_detail"],
    "additionalProperties": False,
}

INSTRUCTIONS = """You classify emergency calls from residents of Bangkok, Thailand. Answers are in Thai.
Return JSON only.
- category: "fire" (fire, smoke, burning), "hazard" (gas leak, chemical, dangerous smell),
  "rescue" (people trapped without fire, drowning, road accident), or "other".
- trapped / injured: the number of people the caller says are trapped / injured.
  Use null when the caller is unsure or did not say. Use 0 only when the caller says nobody.
  Never guess a number. "มีคุณยายติดอยู่ชั้นสอง" means trapped = 1 (the floor is not a count).
- people_detail: a very short Thai phrase about who and where, copied from the caller's words
  (for example "คุณยาย ชั้นสอง"), or "" if there is nothing."""


def _make_client() -> Any | None:
    from dotenv import load_dotenv

    load_dotenv()
    if not os.environ.get("OPENAI_API_KEY"):
        return None
    from openai import OpenAI

    return OpenAI(timeout=MODEL_TIMEOUT_S, max_retries=0)


def classify_with_model(report: CallReport, client: Any, model: str | None = None) -> Classification:
    model = model or os.environ.get("OPENAI_MODEL") or DEFAULT_MODEL
    response = client.responses.create(
        model=model,
        instructions=INSTRUCTIONS,
        input=f"What is happening: {report.what}\nPeople trapped or injured: {report.people or '(not answered)'}",
        text={"format": {"type": "json_schema", "name": "call_classification", "schema": SCHEMA, "strict": True}},
        timeout=MODEL_TIMEOUT_S,
    )
    data = json.loads(response.output_text)
    if data["category"] not in CATEGORIES:
        raise ValueError(f"unknown category {data['category']!r}")
    return Classification(
        category=data["category"],
        trapped=data["trapped"],
        injured=data["injured"],
        people_detail=(data.get("people_detail") or "").strip(),
        source="model",
    )


_UNSET = object()


def classify(report: CallReport, client: Any = _UNSET) -> Classification:
    """Classify with the model when possible, otherwise with keywords."""
    if client is _UNSET:
        client = _make_client()
    if client is None:
        return classify_keywords(report)
    try:
        return classify_with_model(report, client)
    except Exception:  # network, timeout, bad JSON: never break the call
        return classify_keywords(report)
