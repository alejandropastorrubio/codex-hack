"""Fake naga server that plays one dispatch case, for testing how the police command page draws the response.

Serves web/ (at / and at /web/, like the real server's mount) and GET /api/events, an SSE stream that plays the
chosen case for each new connection. Messages have the shapes of codex_hack.events and codex_hack.incidents.to_json
(snapshot {incidents, responders}, incident {incident}, duty {responders}), like scripts/fake_floodlink_events.py,
but a case can hold several incidents and ends in a different way: police accepts or hands over, rescue accepts,
declines, does not answer or has nobody on duty, the same officer takes a second incident, and so on.
Simulated data only: invented callers, responders and arrival times, no real units.

    uv run python scripts/fake_dispatch_cases.py --case police_direct [--speed 2] [--port 8021]
    uv run python scripts/fake_dispatch_cases.py --list
    open http://127.0.0.1:8021/web/command/

The page's ?events= parameter can pick another case without a restart (and its own speed):
    http://127.0.0.1:8021/web/command/?events=/api/events%3Fcase%3Dfar_away%26speed%3D2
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
from urllib.parse import parse_qs, urlparse

WEB = Path(__file__).resolve().parents[1] / "web"


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Desk:
    """A tiny copy of IncidentStore + Broadcaster for one dashboard connection, with several incidents."""

    def __init__(self, send, roster: list[dict]) -> None:
        self.send = send
        self.incidents: dict[str, dict] = {}
        self.roster = list(roster)
        self.items = 0

    def publish(self, inc_id: str) -> None:
        inc = self.incidents[inc_id]
        inc["updated_at"] = now()
        self.send({"type": "incident", "incident": copy.deepcopy(inc)})

    def assignment(self, inc_id: str, agency: str) -> dict:
        return next(a for a in self.incidents[inc_id]["assignments"] if a["agency"] == agency)

    def _line(self, transcript: list, role: str, text: str) -> None:
        self.items += 1
        transcript.append({"role": role, "text": text, "item_id": f"item_{self.items}"})

    @staticmethod
    def _report(call_id: str, summary: str, injuries: str, caller: str | None, lines: list) -> dict:
        return {"call_id": call_id, "reported_at": now(), "connected": True, "transcript": lines,
                "caller_name": caller, "summary": summary, "injuries": injuries}

    # Tools, as server.py runs them

    def create(self, inc_id: str, call_id: str, *, location: str, summary: str, injuries: str = "none",
               caller: str | None = None, said: str = "") -> None:
        lines: list = []
        self._line(lines, "agent", "Bangkok emergency line, what is your emergency?")
        self._line(lines, "caller", said or summary)
        ts = now()
        self.incidents[inc_id] = {"id": inc_id, "type": "flood", "location": location, "summary": summary,
                                  "injuries": injuries, "created_at": ts, "updated_at": ts, "callback_numbers": [],
                                  "reports": [self._report(call_id, summary, injuries, caller, lines)],
                                  "assignments": []}
        self.publish(inc_id)

    def link(self, inc_id: str, call_id: str, *, summary: str, injuries: str, caller: str | None = None,
             said: str = "") -> None:
        lines: list = []
        self._line(lines, "agent", "Bangkok emergency line, what is your emergency?")
        self._line(lines, "caller", said or summary)
        self._line(lines, "agent", "Are you calling about the flood that was already reported?")
        self._line(lines, "caller", "Yes, that's the one.")
        inc = self.incidents[inc_id]
        inc["reports"].append(self._report(call_id, summary, injuries, caller, lines))
        inc["summary"], inc["injuries"] = summary, injuries
        self.publish(inc_id)

    def relocate(self, inc_id: str, location: str) -> None:
        """update_details(location=...): the agent learned a more exact place."""
        self.incidents[inc_id]["location"] = location
        self.publish(inc_id)

    def dispatch(self, inc_id: str, agency: str, requested_by: dict | None = None) -> None:
        on_duty = any(r["agency"] == agency for r in self.roster)
        self.incidents[inc_id]["assignments"].append({
            "agency": agency, "status": "ringing" if on_duty else "no_unit", "dispatched_at": now(),
            "responder": None, "eta_minutes": None, "reason": None, "requested_by": requested_by, "transcript": []})
        self.publish(inc_id)

    def assign(self, inc_id: str, agency: str, **fields) -> None:
        self.assignment(inc_id, agency).update(fields)
        self.publish(inc_id)

    def say(self, inc_id: str, agency: str, role: str, text: str) -> None:
        self._line(self.assignment(inc_id, agency)["transcript"], role, text)
        self.publish(inc_id)

    def hang_up(self, inc_id: str, call_id: str) -> None:
        next(r for r in self.incidents[inc_id]["reports"] if r["call_id"] == call_id)["connected"] = False
        self.publish(inc_id)

    def duty(self, name: str, agency: str) -> None:
        self.roster.append({"name": name, "agency": agency})
        self.send({"type": "duty", "responders": list(self.roster)})


# Building blocks: each returns timed steps, starting at t (seconds).

def report(t, inc, call, location, summary, injuries="none", caller=None):
    return [(t, lambda d: d.create(inc, call, location=location, summary=summary, injuries=injuries, caller=caller)),
            (t + 0.3, lambda d: d.dispatch(inc, "police"))]


def brief(t, inc, agency, name, question="Do you accept, and how many minutes until you arrive?"):
    return [(t, lambda d: d.assign(inc, agency, status="in_briefing", responder=name)),
            (t + 1.0, lambda d: d.say(inc, agency, "agent", f"Flooding reported. {question}"))]


def accept(t, inc, agency, eta, said=None):
    fields = {"status": "accepted", "eta_minutes": eta}
    return [(t, lambda d: d.say(inc, agency, "responder", said or (f"Accept. {eta} minutes." if eta else "Accept."))),
            (t + 0.5, lambda d: d.assign(inc, agency, **fields))]


def hand_over(t, inc, name, reason):
    by = {"name": name, "agency": "police", "reason": reason}
    return [(t, lambda d: d.say(inc, "police", "responder", f"We need the rescue center. {reason}.")),
            (t + 1.0, lambda d: d.dispatch(inc, "rescue", by)),
            (t + 2.0, lambda d: d.say(inc, "police", "responder", "Rescue takes it, I won't go myself.")),
            (t + 2.5, lambda d: d.assign(inc, "police", status="handed_over"))]


def ask_rescue(t, inc, name, reason):
    """The officer asks for the rescue center and keeps the incident."""
    by = {"name": name, "agency": "police", "reason": reason}
    return [(t, lambda d: d.say(inc, "police", "responder", f"Send the rescue center too. {reason}.")),
            (t + 1.0, lambda d: d.dispatch(inc, "rescue", by))]


ASOK = "Asok junction, Sukhumvit Road"
SOI23 = "Sukhumvit Soi 23, near Asok"
NANA = "Nana, Sukhumvit Soi 4"
FLOODED = "The road is flooded knee-high and cars are stalling."
TRAPPED = "Water rising fast; an elderly woman is stuck in her car and cannot get out."

CASES: dict[str, tuple[str, list[dict], list]] = {
    "police_direct": ("Police accepts directly with 6 minutes, no rescue.", [], [
        *report(2, "INC-1", "c1", ASOK, FLOODED),
        *brief(8, "INC-1", "police", "Somchai"),
        *accept(14, "INC-1", "police", 6, "Accept, a patrol car will close the road. Six minutes."),
    ]),
    "handover": ("Police hands over, rescue accepts (truck), then a second caller links and the place gets more exact.", [], [
        *report(2, "INC-1", "c1", ASOK, FLOODED),
        *brief(7, "INC-1", "police", "Somchai"),
        *hand_over(11, "INC-1", "Somchai", "Needs a boat and a pump"),
        *brief(18, "INC-1", "rescue", "Niran"),
        *accept(23, "INC-1", "rescue", 8),
        (34, lambda d: d.link("INC-1", "c2", summary=TRAPPED, injuries="Elderly woman trapped in her car; injuries unknown",
                              caller="Malee", said="I'm at Sukhumvit Soi 23, the water is rising and a woman is stuck in her car.")),
        (38, lambda d: d.relocate("INC-1", SOI23)),
    ]),
    "truck_and_officer": ("Truck drives to Asok; a new incident at Soi 23 and Somchai goes himself: his car to B, truck still to A.", [], [
        *report(2, "INC-1", "c1", ASOK, TRAPPED, "Elderly woman trapped in her car"),
        *brief(7, "INC-1", "police", "Somchai"),
        *hand_over(11, "INC-1", "Somchai", "Needs a boat and a pump"),
        *brief(17, "INC-1", "rescue", "Niran"),
        *accept(22, "INC-1", "rescue", 10),
        *report(32, "INC-2", "c2", SOI23, "Water coming into the shophouses on Soi 23; the owners are moving goods upstairs."),
        *brief(37, "INC-2", "police", "Somchai"),
        *accept(42, "INC-2", "police", 5, "I'll go there myself, five minutes."),
    ]),
    "same_officer_reroute": ("Somchai accepts Nana; while on his way he accepts Asok: the same car re-routes from where it is.", [], [
        *report(2, "INC-1", "c1", NANA, FLOODED),
        *brief(7, "INC-1", "police", "Somchai"),
        *accept(12, "INC-1", "police", 3),
        *report(40, "INC-2", "c2", ASOK, TRAPPED, "Elderly woman trapped in her car"),
        *brief(45, "INC-2", "police", "Somchai"),
        *accept(50, "INC-2", "police", 4, "Asok is worse, I'll go there now. Four minutes."),
    ]),
    "rescue_declined": ("Police asks for rescue; rescue declines (no boat free).", [], [
        *report(2, "INC-1", "c1", ASOK, TRAPPED, "Elderly woman trapped in her car"),
        *brief(7, "INC-1", "police", "Somchai"),
        *ask_rescue(11, "INC-1", "Somchai", "Needs a boat"),
        *accept(15, "INC-1", "police", 7),
        *brief(20, "INC-1", "rescue", "Niran"),
        (25, lambda d: d.say("INC-1", "rescue", "responder", "We can't, all boats are out.")),
        (25.5, lambda d: d.assign("INC-1", "rescue", status="declined", reason="All boats are out")),
    ]),
    "rescue_unanswered": ("Police hands over; nobody at the rescue center answers.", [], [
        *report(2, "INC-1", "c1", ASOK, TRAPPED, "Elderly woman trapped in her car"),
        *brief(7, "INC-1", "police", "Somchai"),
        *hand_over(11, "INC-1", "Somchai", "Needs a boat"),
        (30, lambda d: d.assign("INC-1", "rescue", status="unanswered")),
    ]),
    "rescue_no_unit": ("Police asks for rescue but nobody is on duty there (no_unit at once).",
                       [{"name": "Somchai", "agency": "police"}], [
        *report(2, "INC-1", "c1", ASOK, TRAPPED, "Elderly woman trapped in her car"),
        *brief(7, "INC-1", "police", "Somchai"),
        *ask_rescue(11, "INC-1", "Somchai", "Needs a boat"),
        *accept(16, "INC-1", "police", 7),
    ]),
    "police_declined": ("The officer declines.", [], [
        *report(2, "INC-1", "c1", ASOK, FLOODED),
        *brief(7, "INC-1", "police", "Somchai"),
        (12, lambda d: d.say("INC-1", "police", "responder", "I can't take it, I'm at another accident.")),
        (12.5, lambda d: d.assign("INC-1", "police", status="declined", reason="At another accident")),
    ]),
    "police_unanswered": ("The officer's phone rings out.", [], [
        *report(2, "INC-1", "c1", ASOK, FLOODED),
        (25, lambda d: d.assign("INC-1", "police", status="unanswered")),
    ]),
    "no_eta": ("The officer accepts without an arrival time.", [], [
        *report(2, "INC-1", "c1", ASOK, FLOODED),
        *brief(7, "INC-1", "police", "Somchai"),
        *accept(12, "INC-1", "police", None, "Accept. I don't know how long, the roads are blocked."),
    ]),
    "two_officers": ("Two officers of the same station accept two incidents: beacon says 2 cars on the way.",
                     [{"name": "Somchai", "agency": "police"}, {"name": "Wiroj", "agency": "police"},
                      {"name": "Niran", "agency": "rescue"}], [
        *report(2, "INC-1", "c1", ASOK, FLOODED),
        *brief(7, "INC-1", "police", "Somchai"),
        *accept(11, "INC-1", "police", 9),
        *report(18, "INC-2", "c2", NANA, "Water up to the doors of the shops on Soi 4."),
        *brief(23, "INC-2", "police", "Wiroj"),
        *accept(27, "INC-2", "police", 7),
    ]),
    "unknown_location": ("A caller who cannot say where they are: nothing is drawn for that incident.", [], [
        (2, lambda d: d.create("INC-1", "c1", location="near my house, I don't know the soi", summary=FLOODED,
                               said="The water is in my street, I don't know the name.")),
        (2.3, lambda d: d.dispatch("INC-1", "police")),
        *brief(7, "INC-1", "police", "Somchai"),
        *accept(12, "INC-1", "police", 5),
    ]),
    "estimate_runs_out": ("Police accepts with 1 minute: after a minute the ring goes and the beacon says Estimate reached.", [], [
        *report(2, "INC-1", "c1", ASOK, FLOODED),
        *brief(6, "INC-1", "police", "Somchai"),
        *accept(10, "INC-1", "police", 1, "Accept, I'm just round the corner. One minute."),
    ]),
    "far_away": ("Incidents far from Asok (Ratchada x Lat Phrao, On Nut, Bang Na, Victory Monument), each a different officer.",
                 [{"name": "Somchai", "agency": "police"}, {"name": "Pornthip", "agency": "police"},
                  {"name": "Anan", "agency": "police"}, {"name": "Kanya", "agency": "police"},
                  {"name": "Niran", "agency": "rescue"}], [
        *report(2, "INC-1", "c1", "Ratchada x Lat Phrao intersection", "A bus has stalled in deep water at Ratchada."),
        *brief(6, "INC-1", "police", "Pornthip"),
        *accept(9, "INC-1", "police", 6),
        *report(16, "INC-2", "c2", "On Nut BTS, Sukhumvit 77", "Water knee-high under the On Nut BTS."),
        *brief(20, "INC-2", "police", "Anan"),
        *accept(23, "INC-2", "police", 5),
        *report(30, "INC-3", "c3", "Bang Na intersection", "Bang Na intersection flooded, motorbikes stuck."),
        *brief(34, "INC-3", "police", "Kanya"),
        *accept(37, "INC-3", "police", 8),
        *report(44, "INC-4", "c4", "Victory Monument roundabout", "The roundabout at Victory Monument is under water."),
        *brief(48, "INC-4", "police", "Somchai"),
        *accept(51, "INC-4", "police", 7),
    ]),
}
DEFAULT_ROSTER = [{"name": "Somchai", "agency": "police"}, {"name": "Niran", "agency": "rescue"}]


class Handler(SimpleHTTPRequestHandler):
    speed = 1.0
    case = "police_direct"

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

        query = parse_qs(urlparse(self.path).query)
        case = query.get("case", [self.case])[0]
        speed = float(query.get("speed", [self.speed])[0])
        if case not in CASES:
            send({"type": "snapshot", "incidents": [], "responders": []})
            return
        _, roster, steps = CASES[case]
        desk, start = Desk(send, roster or DEFAULT_ROSTER), time.monotonic()
        try:
            send({"type": "snapshot", "incidents": [], "responders": list(desk.roster)})
            for at, step in sorted(steps, key=lambda s: s[0]):
                time.sleep(max(0.0, start + at / speed - time.monotonic()))
                step(desk)
            while True:  # stay connected, like the real stream
                time.sleep(15)
                with lock:
                    self.wfile.write(b": keepalive\n\n")
                    self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            return


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--case", default="police_direct", choices=sorted(CASES))
    parser.add_argument("--port", type=int, default=8021)
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--list", action="store_true", help="list the cases and exit")
    args = parser.parse_args()
    if args.list:
        for name, (about, _, _) in CASES.items():
            print(f"{name:22} {about}")
        return
    Handler.speed, Handler.case = args.speed, args.case
    server = ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, directory=str(WEB)))
    server.daemon_threads = True
    print(f"Fake naga, case {args.case}, on http://127.0.0.1:{args.port}/web/command/ (speed {args.speed}x, simulated data)")
    server.serve_forever()


if __name__ == "__main__":
    main()
