"""Replay the FloodLink demo calls through incident linking and print what happens.

    uv run python scripts/replay_demo.py            # model if OPENAI_API_KEY is set, else keywords
    uv run python scripts/replay_demo.py --offline  # keywords only, no network at all
    uv run python scripts/replay_demo.py --json     # also print the full incident JSON
    uv run python scripts/replay_demo.py --stage    # only the two stage calls (A and B)

Replay never places calls. It prints the operator briefing the agent would read.
"""

from __future__ import annotations

import argparse
import json
import logging
from datetime import timedelta
from pathlib import Path

from codex_hack.incidents.classify import extract, extract_keywords
from codex_hack.incidents.models import CallReport
from codex_hack.incidents.store import IncidentStore

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "demo_calls.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--offline", action="store_true", help="keyword extraction only, no network")
    parser.add_argument("--json", action="store_true", help="print the full incident JSON")
    parser.add_argument("--stage", action="store_true", help="only the two stage calls")
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="  ! %(message)s")

    store = IncidentStore(extractor=extract_keywords if args.offline else extract)
    calls = [CallReport.from_dict(c) for c in json.loads(FIXTURE.read_text(encoding="utf-8"))["calls"]]
    if args.stage:
        calls = calls[:2]

    print("Calls")
    for call in calls:
        r = store.ingest(call)
        print(f"  {call.received_at:%H:%M:%S}  {call.call_id:<15} -> {r.status:<6} {r.incident_id} v{r.incident_version}"
              f"  {r.category}/{r.colour}  {r.priority}  [{r.extraction_source}]")
        print(f"      {r.reason}")

    now = calls[0].received_at + timedelta(minutes=2)
    incidents = store.list_incidents(now)
    print(f"\n{len(calls)} calls -> {len(incidents)} incidents")
    for inc in incidents:
        f = inc["facts"]
        print(f"  {inc['id']}  {inc['colour']:<5} {inc['category']:<6} {inc['location']['place_name']}"
              f"  reports={inc['report_count']} trapped={f['trapped']['value']}"
              f"{' (conflict)' if f['trapped']['conflict'] else ''} access={f['access']['value']} {inc['priority']}")

    main_incident = incidents[-1] if incidents else None
    if main_incident:
        snap = store.briefing(main_incident["id"], now)
        print(f"\nOperator briefing for {snap['incident_id']} v{snap['version']} ({len(snap['text'])} chars):")
        print(f"  {snap['text']}")

    if args.json:
        print("\nIncident JSON:")
        print(json.dumps(incidents, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
