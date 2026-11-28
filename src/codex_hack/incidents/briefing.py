"""The spoken briefing for the command officer (FloodLink stage 3).

Filled from incident facts with a fixed template, never written freely by a
model, so it contains only what callers reported, says what is unknown or in
conflict, and recommends a kind of unit, never a specific unit or an ETA.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .models import Incident

MAX_CHARS = 600

NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
                "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
                "nineteen", "twenty"]
HAZARD_NOUN = {"flood": "flooding", "fire": "a fire", "hazard": "a hazard", "other": "an emergency"}
RECOMMEND = {
    "flood": "Recommend a water-rescue unit.",
    "fire": "Recommend a fire and rescue unit.",
    "hazard": "Recommend a unit equipped for hazardous materials.",
    "other": "Recommend operator review before any response.",
}
VULNERABILITY_TEXT = {
    "older_adult": "an elderly person",
    "child": "a child",
    "disability": "a person with a disability",
    "pregnant": "a pregnant person",
    "medical": "a person with a medical need",
}
PRECISION_TEXT = {
    "exact_address": "Location is the building the callers named; it is not verified on site.",
    "street": "Location is approximate, street level.",
    "landmark": "Location is approximate, near a landmark.",
    "district": "Location is approximate, district level only.",
    "unknown": "Location is not confirmed.",
}


def num(n: int) -> str:
    return NUMBER_WORDS[n] if 0 <= n < len(NUMBER_WORDS) else str(n)


def _people(n: int) -> str:
    return f"{num(n)} {'person' if n == 1 else 'people'}"


def _water(level: str) -> str:
    level = level.strip().rstrip(".").lower()
    if level.endswith(("deep", "high", "level")):
        return f"{level} water"
    if level.startswith("water"):
        return level
    if "floor" in level:
        return level if level.startswith("the ") else f"the {level}"
    return f"water level: {level}"


def _callers(n: int) -> str:
    return "One caller reports" if n == 1 else f"{num(n).capitalize()} callers report"


def _headline(incident: Incident, facts: dict[str, Any], place: str) -> str:
    n = incident.report_count
    trapped = facts["trapped"]
    if trapped["value"] is not None and trapped["value"] > 0:
        return f"{_callers(n)} {_people(trapped['value'])} trapped at {place}."
    if trapped["conflict"]:
        values = " and ".join(num(v) for v in sorted({r['value'] for r in trapped['reports'] if r['value'] is not None}))
        return f"{_callers(n)} people trapped at {place}, but they disagree on how many: {values}."
    head = f"{_callers(n)} {HAZARD_NOUN[incident.category]} at {place}."
    if trapped["value"] == 0:
        return head + " No one is reported trapped."
    if facts["immediate_danger"]:
        return head + " People may be in danger; the number trapped is unknown."
    return head + " They did not say whether anyone is trapped."


def _caller_facts(incident: Incident, facts: dict[str, Any]) -> list[str]:
    """New details, credited to the caller who gave them, in call order."""
    lines: list[str] = []
    said: set[str] = set()
    injured_by_report = {r["report_id"]: r["value"] for r in facts["injured"]["reports"]}
    for i, r in enumerate(incident.reports, start=1):
        parts: list[str] = []
        for v in r.extraction.vulnerability:
            if f"vul:{v}" not in said:
                parts.append(VULNERABILITY_TEXT[v])
                said.add(f"vul:{v}")
        if r.extraction.access == "blocked" and "access" not in said:
            parts.append("blocked road access")
            said.add("access")
        if r.extraction.water_level and "water" not in said:
            parts.append(_water(r.extraction.water_level))
            said.add("water")
        injured = injured_by_report.get(r.report_id)
        if injured and "injured" not in said:
            parts.append(f"{_people(injured)} injured")
            said.add("injured")
        if parts:
            who = f"Caller {num(i)}" if incident.report_count > 1 else "The caller"
            lines.append(f"{who} reports {' and '.join(parts)}.")
    return lines


def make_briefing(incident: Incident, facts: dict[str, Any], now: datetime) -> str:
    place = incident.location.place_name or incident.location_spoken
    minutes = max(0, int((now - incident.first_report_at).total_seconds() // 60))
    when = "First report less than a minute ago." if minutes == 0 else (
        f"First report {num(minutes)} minute{'s' if minutes != 1 else ''} ago.")
    tail: list[str] = []
    if facts["injured"]["conflict"]:
        tail.append("Callers disagree on the number injured.")
    if incident.possible_duplicate_of:
        tail.append(f"This may be the same incident as {incident.possible_duplicate_of}; please check.")
    tail += [
        PRECISION_TEXT[incident.location.precision],
        RECOMMEND[incident.category],
        f"Incident {incident.id} is on your dashboard.",
    ]
    details = _caller_facts(incident, facts)
    head = [_headline(incident, facts, place)]
    # Drop the oldest-first caller details until it fits; headline and tail always stay.
    while True:
        text = " ".join(head + details + [when] + tail)
        if len(text) <= MAX_CHARS or not details:
            return text[:MAX_CHARS]
        details = details[:-1]
