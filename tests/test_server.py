import json
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "phone_server"))

import server  # noqa: E402
from mock_gps import MockGPS  # noqa: E402

NOW = datetime(2026, 6, 1, 8, 0, 0)


def make_track(points):
    return server._track_from_points([(lat, lon, 10) for lat, lon in points])


def out_and_back():
    # ~10 km east then straight back along the same road
    out = [(53.0, -1.5 + i * 0.01) for i in range(0, 15)]
    return make_track(out + out[-2::-1])


def figure_eight():
    # Two loops crossing at (53.0, -1.5); the crossing is visited twice
    a = [(53.0 + 0.02 * s, -1.5 + 0.02 * c) for s, c in
         [(0, 0), (1, 1), (2, 0), (1, -1), (0, 0)]]
    b = [(53.0 - 0.02 * s, -1.5 + 0.02 * c) for s, c in
         [(1, -1), (2, 0), (1, 1), (0, 0)]]
    return make_track(a + b)


def make_state(track, features=(), gps=None, tmp_path=None):
    route = {"name": "T", "length": round(track[-1]["km"], 1), "track": track,
             "features": list(features), "speeds": {"target": 20}}
    return server.AudaxState(route, gps, tmp_path / "active.json")


def test_load_audax_routes_json_with_track(tmp_path):
    track = [{"km": 0, "lat": 53.0, "lon": -1.5, "ele": 5},
             {"km": 10, "lat": 53.0, "lon": -1.36, "ele": 9}]
    f = tmp_path / "audax_routes.json"
    f.write_text(json.dumps({"routes": [
        {"name": "NoTrack", "length": 5, "features": []},
        {"name": "R", "length": 10, "track": track, "features": []}]}))
    assert server.load_route(f)["name"] == "R"
    assert server.load_route(f, 0)["name"] == "NoTrack"


def test_load_existing_repo_routes_without_track():
    r = server.load_route(ROOT / "audax_routes.json")
    assert r["name"] == "Canterbury Day 1" and r["features"]


def test_load_gpx(tmp_path):
    gpx = tmp_path / "r.gpx"
    pts = "".join('<trkpt lat="53.0" lon="%.3f"><ele>%d</ele></trkpt>' % (-1.5 + i * 0.01, i)
                  for i in range(11))
    gpx.write_text('<gpx xmlns="http://www.topografix.com/GPX/1/1"><wpt lat="53.0" lon="-1.45">'
                   '<name>Cafe</name></wpt><trk><name>Ride</name><trkseg>%s</trkseg></trk></gpx>' % pts)
    r = server.load_route(gpx)
    assert r["name"] == "Ride"
    assert 6.5 < r["length"] < 7.5
    assert r["features"][0]["name"] == "Cafe"
    assert 3 < r["features"][0]["dist"] < 4


def test_discover_prefers_newer_active(tmp_path):
    dl = tmp_path / "dl"
    dl.mkdir()
    (dl / "audax_routes.json").write_text("{}")
    sample = tmp_path / "sample.json"
    assert server.discover_route(None, dl, tmp_path / "none.json", sample) == dl / "audax_routes.json"
    active = tmp_path / "active.json"
    active.write_text("{}")
    import os
    os.utime(active, (9999999999, 9999999999))
    assert server.discover_route(None, dl, active, sample) == active
    assert server.discover_route(None, tmp_path / "missing", tmp_path / "none.json", sample) == sample


def test_snap_out_and_back_never_jumps_back():
    track = out_and_back()
    total = track[-1]["km"]
    outbound_pts = [(p["lat"], p["lon"]) for p in track]
    last, seen = None, []
    for lat, lon in outbound_pts:
        km, d = server.snap_to_track(track, lat, lon, last)
        assert d < 5
        if last is not None:
            assert km >= last - 0.01
        last = km
        seen.append(km)
    assert seen[-1] == pytest.approx(total, abs=0.05)
    # Turnaround: a point on the outbound leg near the turn stays outbound
    km, _ = server.snap_to_track(track, 53.0, -1.5 + 0.12, last_km=track[12]["km"])
    assert km < total / 2 + 1


def test_snap_figure_eight_crossing_progresses():
    track = figure_eight()
    last, kms = None, []
    # Walk densely so each step stays in the forward window
    for i in range((len(track) - 1) * 20 + 1):
        pos = i / 20
        lo = min(int(pos), len(track) - 2)
        a, b = track[lo], track[lo + 1]
        t = pos - lo
        lat, lon = a["lat"] + t * (b["lat"] - a["lat"]), a["lon"] + t * (b["lon"] - a["lon"])
        km, _ = server.snap_to_track(track, lat, lon, last, window_km=1.0)
        if last is not None:
            assert km >= last - 0.01, (i, km, last)
        last = km
        kms.append(km)
    assert kms[-1] == pytest.approx(track[-1]["km"], abs=0.05)


def test_mock_gps_steps_along_route():
    track = out_and_back()
    gps = MockGPS(point_at_km=lambda km: server.point_at_km(track, km)[:2])
    gps.set_km(3.0)
    fix = gps.get_fix()
    km, d = server.snap_to_track(track, fix["lat"], fix["lon"])
    assert km == pytest.approx(3.0, abs=0.05) and d < 5


@pytest.fixture
def live(tmp_path):
    track = out_and_back()
    gps = MockGPS(point_at_km=lambda km: server.point_at_km(track, km)[:2])
    state = make_state(track, [{"type": "start", "name": "Start"}], gps, tmp_path)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(state))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield state, gps, "http://127.0.0.1:%d" % httpd.server_address[1]
    httpd.shutdown()
    httpd.server_close()


def post(url, fields):
    data = urllib.parse.urlencode(fields).encode()

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    try:
        return urllib.request.build_opener(NoRedirect).open(urllib.request.Request(url, data)).status
    except urllib.error.HTTPError as e:
        return e.code


def get_json(url):
    with urllib.request.urlopen(url) as r:
        return json.load(r)


def test_edit_adds_info_with_interpolation_and_status(live, tmp_path):
    state, gps, base = live
    assert post(base + "/edit", {"type": "info", "name": "Info 1: Postbox code",
                                 "km": "4", "closing": "09:30"}) == 303
    assert post(base + "/edit", {"type": "control", "name": "Control 1", "km": "8"}) == 303
    info = state.route["features"][1]
    expected = server.point_at_km(state.track, 4)
    assert info["lat"] == pytest.approx(expected[0], abs=1e-5)
    assert info["lon"] == pytest.approx(expected[1], abs=1e-5)
    # persisted immediately
    saved = json.loads((tmp_path / "active.json").read_text())["routes"][0]
    assert [f["name"] for f in saved["features"]] == ["Start", "Info 1: Postbox code", "Control 1"]

    gps.set_km(1.0)
    s = get_json(base + "/status.json")
    ev = s["next_event"]
    assert ev["type"] == "info" and ev["question"] == "Info 1: Postbox code"
    assert ev["km_to_go"] == pytest.approx(3.0, abs=0.2)
    assert ev["closing_time"] == "09:30"
    assert isinstance(ev["time_in_hand_mins"], int)
    assert s["recommended_sleep_mins"] == 1  # approaching an info question
    assert s["upcoming_events"][0]["name"] == "Control 1"
    assert s["km_done"] == pytest.approx(1.0, abs=0.1)
    assert s["km_remaining"] == pytest.approx(s["km_total"] - s["km_done"], abs=0.11)


def test_edit_rejects_bad_input(live):
    _, _, base = live
    assert post(base + "/edit", {"type": "bogus", "name": "x", "km": "1"}) == 400
    assert post(base + "/edit", {"type": "info", "name": "x", "km": "999"}) == 400
    assert post(base + "/edit", {"type": "info", "name": "x", "km": "1", "closing": "99:99"}) == 400
    assert "<form" in urllib.request.urlopen(base + "/edit").read().decode()


def test_edit_json_post_interpolates_coordinates(live):
    state, _, base = live
    request = urllib.request.Request(
        base + "/edit",
        data=json.dumps({
            "type": "stop",
            "name": "Village shop",
            "km": 5,
            "closing": "10:15",
        }).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request) as response:
        payload = json.load(response)
    assert payload["ok"] is True
    stop = next(f for f in state.route["features"] if f["name"] == "Village shop")
    expected = server.point_at_km(state.track, 5)
    assert stop["lat"] == pytest.approx(expected[0], abs=1e-5)
    assert stop["lon"] == pytest.approx(expected[1], abs=1e-5)
    assert stop["closing"] == "10:15"


def test_status_climb_and_sleep_hints(tmp_path):
    track = out_and_back()
    gps = MockGPS(point_at_km=lambda km: server.point_at_km(track, km)[:2])
    feats = [{"type": "climb", "name": "Hill", "dist_start": 6, "dist_end": 8,
              "elevation_start": 100, "elevation_end": 180, "estimated_minutes": 47}]
    state = make_state(track, feats, gps, tmp_path)
    gps.set_km(0.5)
    ev = state.build_status(NOW)["next_event"]
    assert ev["type"] == "climb"
    assert (ev["length_km"], ev["gain_m"], ev["avg_gradient_pct"]) == (2.0, 80, 4.0)
    assert ev["estimated_minutes"] == 47
    assert state.build_status(NOW)["recommended_sleep_mins"] == 5
    gps.set_km(3.0)
    assert state.build_status(NOW)["recommended_sleep_mins"] == 2
    gps.set_km(5.5)
    assert state.build_status(NOW)["recommended_sleep_mins"] == 1
