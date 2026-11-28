import gzip
import json
from contextlib import contextmanager
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from codex_hack.__main__ import create_server

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "synthetic-flood-replay.json"


@contextmanager
def local_server(replay, **options):
    with create_server(0, replay=replay, **options) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def test_replay_serves_geometry_with_observation_provenance():
    with local_server(FIXTURE) as base:
        with urlopen(f"{base}/api/flood/replay", timeout=3) as response:
            assert response.headers.get_content_type() == "application/json"
            body = json.load(response)
        assert body["mode"] == "replay"
        assert body["observation"]["date"] == "2025-11-23"
        assert body["source"]["name"] == "Synthetic test data"
        assert body["geojson"]["features"][0]["geometry"]["type"] == "Polygon"


def test_missing_replay_returns_setup_error(tmp_path):
    with local_server(tmp_path / "missing.json") as base:
        with pytest.raises(HTTPError) as failure:
            urlopen(f"{base}/api/flood/replay", timeout=3)
        with failure.value as response:
            assert response.code == 503
            assert json.load(response)["error"] == "replay_unavailable"


def test_dashboard_data_is_served_in_the_requested_encoding(tmp_path):
    payload = b'{"observation":{"date":"2024-12-04"}}'
    (tmp_path / "hat-yai-2024-12-04.json.gz").write_bytes(gzip.compress(payload))
    with local_server(FIXTURE, dashboard=tmp_path) as base:
        url = f"{base}/api/flood/observations/hat-yai-2024-12-04"
        with urlopen(url, timeout=3) as response:
            assert response.read() == payload
        with urlopen(Request(url, headers={"Accept-Encoding": "gzip"}), timeout=3) as response:
            assert response.headers["Content-Encoding"] == "gzip"
            assert gzip.decompress(response.read()) == payload
        with pytest.raises(HTTPError) as failure:
            urlopen(f"{base}/api/flood/catalog", timeout=3)
        assert failure.value.code == 503
