"""Replay the three demo calls through incident grouping and print what happens.

    uv run python scripts/replay_demo.py            # model if OPENAI_API_KEY is set, else keywords
    uv run python scripts/replay_demo.py --offline  # keywords + local gazetteer only, no network
    uv run python scripts/replay_demo.py --json     # also print the full incident JSON
"""

from __future__ import annotations

import argparse
import json
from datetime import timedelta
from pathlib import Path

from codex_hack.incidents.classify import classify, classify_keywords
from codex_hack.incidents.geocode import locate
from codex_hack.incidents.models import CallReport
from codex_hack.incidents.store import IncidentStore

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "demo_calls.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--offline", action="store_true", help="no model, no Nominatim")
    parser.add_argument("--json", action="store_true", help="print the full incident JSON")
    args = parser.parse_args()

    store = IncidentStore(
        classifier=classify_keywords if args.offline else classify,
        locator=(lambda text: locate(text, use_network=False)) if args.offline else locate,
    )
    calls = [CallReport.from_dict(c) for c in json.loads(FIXTURE.read_text(encoding="utf-8"))["calls"]]

    print("Calls")
    for call in calls:
        result = store.ingest(call)
        print(
            f"  {call.received_at:%H:%M:%S}  {call.caller_name:<10} -> {result.status:<6} "
            f"{result.incident_id}  {result.category}/{result.colour}  callers={result.caller_count}  "
            f"[{result.classification_source}]"
        )

    now = calls[0].received_at + timedelta(minutes=3)
    incidents = store.list_incidents(now)
    print(f"\n{len(calls)} calls -> {len(incidents)} incidents")
    for inc in incidents:
        print(
            f"  {inc['id']}  {inc['colour']:<6} {inc['category']:<6} {inc['place_name']}  "
            f"callers={inc['caller_count']} trapped={inc['trapped']} injured={inc['injured']} "
            f"severity={inc['severity']}"
        )

    fire = next((i for i in incidents if i["category"] == "fire"), None)
    if fire:
        print(f"\nBriefing for {fire['id']} ({len(fire['briefing'])} chars, read 3 min after the first call):")
        print(f"  {fire['briefing']}")

    if args.json:
        print("\nIncident JSON:")
        print(json.dumps(incidents, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
