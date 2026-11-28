"""A short spoken Thai briefing for fire and rescue crews.

Filled from incident fields with a fixed template, never written freely by a
model, so it only ever contains what callers reported.
"""

from __future__ import annotations

import re
from datetime import datetime

from .models import Count, Incident

MAX_CHARS = 400

TYPE_TH = {
    "fire": "ไฟไหม้",
    "hazard": "แก๊สหรือสารเคมีรั่ว",
    "rescue": "กู้ภัย",
    "other": "เหตุอื่น ๆ",
}
SEVERITY_TH = {"high": "สูง", "medium": "ปานกลาง"}
UNKNOWN_PEOPLE_TH = "ผู้แจ้งไม่ทราบว่ามีผู้ติดค้างหรือบาดเจ็บหรือไม่"

_POLITE = re.compile(r"(ครับผม|ครับ|ค่ะ|คะ|จ้ะ|จ้า)(?=\s|$|[!?.,])")


def clean_spoken(text: str) -> str:
    """Drop polite particles and exclamation marks from spoken Thai."""
    text = _POLITE.sub("", text)
    text = re.sub(r"[!?]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _minutes_ago(first: datetime, now: datetime) -> str:
    minutes = max(0, int((now - first).total_seconds() // 60))
    if minutes == 0:
        return "รายแรกเมื่อไม่ถึงหนึ่งนาทีที่แล้ว"
    return f"รายแรกเมื่อ {minutes} นาทีที่แล้ว"


def _count_phrase(count: Count, yes: str, no: str, unknown: str) -> str:
    if count is None:
        return unknown
    if count == 0:
        return no
    return yes.format(n=count)


def _people(incident: Incident, with_details: bool) -> str:
    trapped, injured = incident.trapped, incident.injured
    if trapped is None and injured is None:
        return UNKNOWN_PEOPLE_TH
    trapped_text = _count_phrase(
        trapped,
        "มีผู้ติดค้าง {n} คน",
        "ไม่มีผู้ติดค้าง",
        "ไม่ทราบว่ามีผู้ติดค้างหรือไม่",
    )
    details = incident.people_details
    if with_details and details and (trapped or injured):
        trapped_text += f" ({', '.join(details)})"
    injured_text = _count_phrase(
        injured,
        "มีผู้บาดเจ็บ {n} คน",
        "ไม่มีผู้บาดเจ็บ",
        "ไม่ทราบว่ามีผู้บาดเจ็บหรือไม่",
    )
    return f"{trapped_text} {injured_text}"


def _compose(incident: Incident, now: datetime, location: str, with_details: bool) -> str:
    return " ".join(
        [
            f"แจ้งเหตุ{TYPE_TH[incident.category]} ที่ {location}",
            f"มีผู้แจ้ง {incident.caller_count} ราย",
            _minutes_ago(incident.first_report_at, now),
            _people(incident, with_details),
            f"ระดับความรุนแรง{SEVERITY_TH[incident.severity]}",
        ]
    )


def make_briefing(incident: Incident, now: datetime) -> str:
    location = clean_spoken(incident.location_spoken)
    text = _compose(incident, now, location, with_details=True)
    if len(text) <= MAX_CHARS:
        return text
    # Too long: drop the caller details first, then shorten the location.
    text = _compose(incident, now, location, with_details=False)
    if len(text) <= MAX_CHARS:
        return text
    overflow = len(text) - MAX_CHARS
    short_location = location[: max(10, len(location) - overflow - 1)].rstrip() + "…"
    return _compose(incident, now, short_location, with_details=False)[:MAX_CHARS]
