"""Language modes for every agent: English, Thai, or both.

FloodLink is built for Thailand, so callers and responders must be able to use
Thai as well as English. The live hackathon demo runs in English for
reliability, but nothing is English-only:

- ``FLOODLINK_LANGUAGE=en``   English (default, used for the live demo)
- ``FLOODLINK_LANGUAGE=th``   Thai
- ``FLOODLINK_LANGUAGE=both`` the agent answers in whichever language the caller
  or responder speaks, and switches if they switch

A page can override the mode for one call with ``?lang=th`` (or en, both), so
Thai can be shown without restarting the server.

Data written by the agents (incident type, summary, injuries) stays in English
in every mode, so every responder and the dashboard can read every incident.
Caller transcripts are kept in the language that was spoken.
"""

from __future__ import annotations

import logging
import os
from typing import Literal

log = logging.getLogger(__name__)

Mode = Literal["en", "th", "both"]
MODES: tuple[Mode, ...] = ("en", "th", "both")
DEFAULT: Mode = "en"

GREETING_EN = "Bangkok emergency line, what is your emergency?"
GREETING_TH = "สายด่วนเหตุฉุกเฉินกรุงเทพฯ ค่ะ เกิดเหตุอะไรคะ"
GREETINGS: dict[str, str] = {
    "en": GREETING_EN,
    "th": GREETING_TH,
    "both": f"{GREETING_EN} {GREETING_TH}",
}

NO_INFO_EN = "I don't have that information."
NO_INFO_TH = "ไม่มีข้อมูลส่วนนั้นค่ะ"

_THAI_POLITE = "In Thai, speak politely as a female call-taker: end sentences with ค่ะ, and questions with คะ."

_DATA_RULE = (
    "Write every report_incident field in English, so every responder and the dashboard can read it. "
    "Write the location as the caller said it; if they said it in Thai, add the English name in brackets, "
    "for example 'แยกอโศก (Asok junction)'. Read the location back in the caller's language. "
    "System messages from the server are in English: relay them to the caller in the caller's language."
)

INTAKE_RULES: dict[str, str] = {
    "en": "Always speak English, whatever language or accent you hear.",
    "th": (
        "Speak Thai. Callers may use English words for places, roads or numbers: understand them and keep "
        f"place names as the caller said them. {_THAI_POLITE} {_DATA_RULE} "
        'To ask about an open incident, say: "ใช่เหตุ{type}ที่{location}ที่มีคนแจ้งไว้แล้วหรือเปล่าคะ"'
    ),
    "both": (
        "Answer in the language the caller speaks, Thai or English. If the caller switches language, "
        f"switch with them. {_THAI_POLITE} {_DATA_RULE}"
    ),
}

BRIEFING_RULES: dict[str, str] = {
    "en": "Always speak English, whatever language or accent you hear, in short, calm sentences.",
    "th": (
        f"Speak Thai in short, calm sentences. {_THAI_POLITE} The FACTS and caller conversations may be in "
        "English or Thai: brief in Thai and keep place names as given."
    ),
    "both": (
        "Start in English in short, calm sentences. If the responder answers in Thai, continue in Thai. "
        f"{_THAI_POLITE} The FACTS and caller conversations may be in English or Thai: brief in the "
        "language you are speaking and keep place names as given."
    ),
}

NO_INFO: dict[str, str] = {
    "en": f'say "{NO_INFO_EN}"',
    "th": f'say "{NO_INFO_TH}"',
    "both": f'say "{NO_INFO_EN}", or in Thai "{NO_INFO_TH}"',
}

TRANSCRIPTION_LANGUAGES: dict[str, list[str]] = {
    "en": ["en"],
    "th": ["th"],
    "both": ["th", "en"],
}

# Place names that help transcription spell Bangkok locations, in English and Thai script.
# Kept short: a long list biases the model into inserting place names that were never said
# (a live test turned "Hi, my name is" into "Phaya My name is"). See docs/live-test-findings.md.
KEYWORDS_EN = ["Bangkok", "Sukhumvit", "Asok", "Asok Montri", "Silom", "Siam", "soi", "BTS", "MRT"]
KEYWORDS_TH = ["กรุงเทพ", "สุขุมวิท", "อโศก", "แยกอโศก", "อโศกมนตรี", "สีลม", "สยาม", "ซอย", "บีทีเอส", "เอ็มอาร์ที"]


def mode(override: str | None = None) -> Mode:
    """The language for one call: the page's ``?lang=`` if valid, else FLOODLINK_LANGUAGE, else English."""
    for source, value in (("?lang", override), ("FLOODLINK_LANGUAGE", os.getenv("FLOODLINK_LANGUAGE"))):
        if value:
            value = value.strip().lower()
            if value in MODES:
                return value  # type: ignore[return-value]
            log.warning("%s=%r is not one of %s; ignoring it", source, value, ", ".join(MODES))
    return DEFAULT


def keywords(m: Mode) -> list[str]:
    return KEYWORDS_EN if m == "en" else KEYWORDS_EN + KEYWORDS_TH
