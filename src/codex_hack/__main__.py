"""Serve the flood replay and its local map assets."""

import argparse
import gzip
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import mimetypes
from pathlib import Path
from urllib.parse import urlsplit

PROJECT = Path(__file__).resolve().parents[2]
REPLAY = PROJECT / "_local" / "hat-yai-replay.json"
DASHBOARD = PROJECT / "_local" / "flood-dashboard"
DASHBOARD_FILES = {
    "/api/flood/catalog": "catalog.json",
    "/api/flood/context": "context.json.gz",
    "/api/flood/districts": "districts.json.gz",
    "/api/flood/observations/hat-yai-2025-11-23": "hat-yai-2025-11-23.json.gz",
    "/api/flood/observations/hat-yai-2024-12-04": "hat-yai-2024-12-04.json.gz",
}
ASSETS = {
    "/": "index.html",
    "/map.css": "map.css",
    "/map.js": "map.js",
    "/thailand.geojson": "thailand.geojson",
    "/world.geojson": "world.geojson",
    "/vendor/leaflet.css": "vendor/leaflet.css",
    "/vendor/leaflet.js": "vendor/leaflet.js",
}


class FloodHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, replay: Path, dashboard: Path, **kwargs):
        self.replay = replay
        self.dashboard = dashboard
        super().__init__(*args, **kwargs)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/flood/replay":
            try:
                replay = self.replay.read_bytes()
            except OSError:
                self.respond(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    "application/json",
                    b'{"error":"replay_unavailable","message":"Prepare the Hat Yai replay using the README."}',
                )
                return
            self.respond(HTTPStatus.OK, "application/json", replay)
            return

        prepared_file = DASHBOARD_FILES.get(path)
        if prepared_file is not None:
            self.serve_prepared_file(prepared_file)
            return

        asset = ASSETS.get(path)
        if asset is None:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        try:
            content = (PROJECT / "web" / asset).read_bytes()
        except OSError:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        content_type = "application/geo+json" if asset.endswith(".geojson") else mimetypes.guess_type(asset)[0]
        self.respond(HTTPStatus.OK, content_type, content)

    def serve_prepared_file(self, filename):
        try:
            data = (self.dashboard / filename).read_bytes()
        except OSError:
            self.respond(
                HTTPStatus.SERVICE_UNAVAILABLE,
                "application/json",
                b'{"error":"dashboard_unavailable","message":"Prepare the flood dashboard using the README."}',
            )
            return

        compressed = filename.endswith(".gz")
        coding = None
        if compressed:
            encodings = self.headers.get("Accept-Encoding", "").lower().split(",")
            accepts_gzip = any(
                value.strip() == "gzip" for value in encodings
            )
            if accepts_gzip:
                coding = "gzip"
            else:
                data = gzip.decompress(data)
        self.respond(HTTPStatus.OK, "application/json", data, coding=coding, varies=compressed)

    def respond(self, status, content_type, content, *, coding=None, varies=False):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        if coding:
            self.send_header("Content-Encoding", coding)
        if varies:
            self.send_header("Vary", "Accept-Encoding")
        self.end_headers()
        self.wfile.write(content)


def create_server(port: int, replay: Path = REPLAY, dashboard: Path = DASHBOARD):
    handler = partial(FloodHandler, replay=replay, dashboard=dashboard)
    return ThreadingHTTPServer(("127.0.0.1", port), handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with create_server(args.port) as server:
        print(f"Flood dashboard ready at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
