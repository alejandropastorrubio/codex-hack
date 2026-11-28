"""Fake FloodLink server for testing the police command page's live mode without OpenAI or phones.

Serves web/ (at / and at /web/, like the real server's mount) and GET /api/events, an SSE stream that plays
the Asok demo (docs/demo-script.md) in about 70 s for each new connection. Messages have the same shape as
codex_hack.events and codex_hack.incidents.to_json: snapshot {incidents, responders}, incident {incident},
duty {responders}. Transcript lines arrive one by one, as the real store publishes them, and caller lines
spoken before report_incident are attached when the report is created. Simulated data only.

    uv run python scripts/fake_floodlink_events.py --port 8020 [--speed 2]
    open http://127.0.0.1:8020/web/command/
"""

from __future__ import annotations

import argparse
import copy
import json
import threading
import time
from datetime import UTC, datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"
INC = "INC-1"
ONE, TWO, POL, RES = "rtc_caller_one", "rtc_caller_two", "rtc_brief_police", "rtc_brief_rescue"


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Demo:
    """A tiny copy of IncidentStore + Broadcaster for one dashboard connection."""

    def __init__(self, send) -> None:
        self.send = send
        self.incident: dict | None = None
        self.pending: dict[str, list[dict]] = {}
        self.items = 0
        self.roster = [{"name": "Somchai", "agency": "police"}]

    def publish(self) -> None:
        self.incident["updated_at"] = now()
        self.send({"type": "incident", "incident": copy.deepcopy(self.incident)})

    def report(self, call_id: str) -> dict | None:
        return next((r for r in (self.incident or {}).get("reports", []) if r["call_id"] == call_id), None)

    def assignment(self, agency: str) -> dict | None:
        return next((a for a in (self.incident or {}).get("assignments", []) if a["agency"] == agency), None)

    def line(self, call_id: str, role: str, text: str) -> None:
        self.items += 1
        entry = {"role": role, "text": text, "item_id": f"item_{self.items}"}
        target = self.report(call_id)
        if call_id in (POL, RES):
            target = self.assignment("police" if call_id == POL else "rescue")
        if target is None:
            self.pending.setdefault(call_id, []).append(entry)
            return
        target["transcript"].append(entry)
        self.publish()

    def new_report(self, call_id: str, **fields) -> dict:
        return {"call_id": call_id, "reported_at": now(), "connected": True,
                "transcript": self.pending.pop(call_id, []), "caller_name": None, "summary": "", "injuries": "", **fields}

    # Tools, as server.py runs them

    def create(self, call_id: str, **fields) -> None:
        ts = now()
        self.incident = {"id": INC, "type": "flood", "location": fields["location"], "summary": fields["summary"],
                         "injuries": fields["injuries"], "created_at": ts, "updated_at": ts, "callback_numbers": [],
                         "reports": [self.new_report(call_id, summary=fields["summary"], injuries=fields["injuries"])],
                         "assignments": []}
        self.publish()

    def dispatch(self, agency: str, requested_by: dict | None = None) -> None:
        self.incident["assignments"].append({"agency": agency, "status": "ringing", "dispatched_at": now(),
                                             "responder": None, "eta_minutes": None, "reason": None,
                                             "requested_by": requested_by, "transcript": []})
        self.publish()

    def link(self, call_id: str, summary: str, injuries: str) -> None:
        self.incident["reports"].append(self.new_report(call_id, summary=summary, injuries=injuries))
        self.incident["summary"], self.incident["injuries"] = summary, injuries
        self.publish()

    def details(self, call_id: str, caller_name: str, callback: str) -> None:
        self.report(call_id)["caller_name"] = caller_name
        if callback not in self.incident["callback_numbers"]:
            self.incident["callback_numbers"].append(callback)
        self.publish()

    def assign(self, agency: str, **fields) -> None:
        self.assignment(agency).update(fields)
        self.publish()

    def hang_up(self, call_id: str) -> None:
        self.report(call_id)["connected"] = False
        self.publish()

    def duty(self, name: str, agency: str) -> None:
        self.roster.append({"name": name, "agency": agency})
        self.send({"type": "duty", "responders": list(self.roster)})


BOAT = "Boat for the elderly woman stuck in her car"
SCRIPT = [
    (0.0, lambda d: d.send({"type": "snapshot", "incidents": [], "responders": list(d.roster)})),
    (1.5, lambda d: d.duty("Niran", "rescue")),
    # Stage 1: caller one. Lines before report_incident wait in pending, like IncidentStore._pending.
    (3.0, lambda d: d.line(ONE, "agent", "Bangkok emergency line, what is your emergency?")),
    (6.0, lambda d: d.line(ONE, "caller", "The road at Asok junction is flooded. The water is knee-high and cars are stalling.")),
    (8.0, lambda d: d.line(ONE, "agent", "Where exactly is this? A road, soi, junction or BTS station is fine.")),
    (11.0, lambda d: d.line(ONE, "caller", "Asok junction, where Sukhumvit Road crosses Asok Montri, by the BTS.")),
    (12.5, lambda d: d.line(ONE, "agent", "Is anyone hurt, trapped or in danger?")),
    (14.0, lambda d: d.line(ONE, "caller", "No, nobody's hurt.")),
    (15.0, lambda d: d.create(ONE, location="Asok junction, Sukhumvit Road", injuries="none",
                              summary="The road at Asok junction is flooded knee-high and cars are stalling.")),
    (15.2, lambda d: d.dispatch("police")),
    (16.5, lambda d: d.line(ONE, "agent", "Police (191) is being alerted. Please stay on the line. Can I have your name and a number to call you back on?")),
    (19.0, lambda d: d.line(ONE, "caller", "Somsri. 081 234 5678.")),
    (19.5, lambda d: d.details(ONE, "Somsri", "0812345678")),
    (21.0, lambda d: d.line(ONE, "agent", "So that's Asok junction, where Sukhumvit Road crosses Asok Montri. Is that correct?")),
    (23.0, lambda d: d.line(ONE, "caller", "Yes, that's right.")),
    (25.0, lambda d: d.hang_up(ONE)),
    # Stage 2: caller two, linked after confirming.
    (27.0, lambda d: d.line(TWO, "agent", "Bangkok emergency line, what is your emergency?")),
    (30.0, lambda d: d.line(TWO, "caller", "The water is rising really fast at Asok junction, and an elderly woman is stuck in her car.")),
    (32.0, lambda d: d.line(TWO, "agent", "Are you calling about the flood at Asok junction that was already reported?")),
    (33.5, lambda d: d.line(TWO, "caller", "Yes, that's the one.")),
    (34.5, lambda d: d.line(TWO, "agent", "Is anyone hurt, trapped or in danger?")),
    (37.0, lambda d: d.line(TWO, "caller", "She can't get out of the car. I don't know if she's hurt.")),
    (38.0, lambda d: d.link(TWO, summary="Water rising fast at Asok junction; an elderly woman is stuck in her car and cannot get out.",
                            injuries="Elderly woman trapped in her car; injuries unknown")),
    (39.5, lambda d: d.line(TWO, "agent", "Help is already being arranged for this incident, and your details were passed on. Can I have your name and a number to call you back on?")),
    (42.0, lambda d: d.line(TWO, "caller", "Malee. 089 876 5432.")),
    (42.5, lambda d: d.details(TWO, "Malee", "0898765432")),
    (44.0, lambda d: d.line(TWO, "agent", "So that's Asok junction, Sukhumvit Road. Is that correct?")),
    (45.0, lambda d: d.line(TWO, "caller", "Yes.")),
    # Stage 3: Somchai answers, asks for the rescue center, accepts.
    (47.0, lambda d: d.assign("police", status="in_briefing", responder="Somchai")),
    (48.0, lambda d: d.line(POL, "agent", "Flooding at Asok junction, where Sukhumvit Road crosses Asok Montri. The water is rising fast and an elderly woman is stuck in her car; injuries unknown. Two callers reported it. Do you accept, and how many minutes until you arrive?")),
    (50.0, lambda d: d.line(POL, "responder", "How deep is the water?")),
    (51.0, lambda d: d.line(POL, "agent", "Caller one said knee-high, and caller two said it is rising fast.")),
    (53.0, lambda d: d.line(POL, "responder", "We need the rescue center to send a boat for the woman.")),
    (54.0, lambda d: d.line(POL, "agent", "To confirm: you want the rescue center, for a boat?")),
    (55.0, lambda d: d.line(POL, "responder", "Yes.")),
    (55.5, lambda d: d.dispatch("rescue", {"name": "Somchai", "agency": "police", "reason": BOAT})),
    (56.5, lambda d: d.line(POL, "agent", "The rescue center is being rung now. Do you accept the incident yourself?")),
    (58.5, lambda d: d.line(POL, "responder", "Yes, a patrol car will close the road. Ten minutes.")),
    (59.0, lambda d: d.assign("police", status="accepted", eta_minutes=10)),
    # Stage 4: Niran answers and accepts with 5 minutes.
    (61.0, lambda d: d.assign("rescue", status="in_briefing", responder="Niran")),
    (62.0, lambda d: d.line(RES, "agent", "Somchai from police requested the rescue center: a boat for an elderly woman stuck in her car. Flooding at Asok junction, water rising fast, two callers. Do you accept, and how many minutes until you arrive?")),
    (65.0, lambda d: d.line(RES, "responder", "Accept. We'll be there with a boat in 5 minutes.")),
    (65.5, lambda d: d.assign("rescue", status="accepted", eta_minutes=5)),
    (66.0, lambda d: d.line(RES, "agent", "Accepted, about 5 minutes. Goodbye.")),
    # Stage 5: caller two hears it, then hangs up.
    (67.5, lambda d: d.line(TWO, "agent", "Update: the rescue center accepted and is about 5 minutes away.")),
    (71.0, lambda d: d.hang_up(TWO)),
]


class Handler(SimpleHTTPRequestHandler):
    speed = 1.0

    def log_message(self, fmt, *args) -> None:  # quiet static file logs
        if "/api/" in (args[0] if args else ""):
            super().log_message(fmt, *args)

    def translate_path(self, path: str) -> str:
        if path.startswith("/web/"):
            path = path[4:]
        return super().translate_path(path)

    def do_GET(self) -> None:
        if self.path.startswith("/api/events"):
            return self.events()
        return super().do_GET()

    def events(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        lock = threading.Lock()

        def send(message: dict) -> None:
            with lock:
                self.wfile.write(f"data: {json.dumps(message)}\n\n".encode())
                self.wfile.flush()

        demo, start = Demo(send), time.monotonic()
        try:
            for at, step in SCRIPT:
                time.sleep(max(0.0, start + at / self.speed - time.monotonic()))
                step(demo)
            while True:  # stay connected, like the real stream
                time.sleep(15)
                with lock:
                    self.wfile.write(b": keepalive\n\n")
                    self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            return


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--port", type=int, default=8020)
    parser.add_argument("--speed", type=float, default=1.0)
    args = parser.parse_args()
    Handler.speed = args.speed
    server = ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, directory=str(WEB)))
    server.daemon_threads = True
    print(f"Fake FloodLink on http://127.0.0.1:{args.port}/web/command/ (speed {args.speed}x, simulated data)")
    server.serve_forever()


if __name__ == "__main__":
    main()
