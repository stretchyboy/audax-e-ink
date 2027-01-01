#!/usr/bin/env python3
"""Phone-side GPS & route server for the audax-e-ink Badger 2040 W.

Standard library only (runs in Termux without pip). Endpoints:
  GET  /status.json  compact status for the Badger
  GET  /edit         start-line form for brevet card entries
  POST /edit         add (or delete) an entry; persisted to active_route.json
"""
import argparse
import bisect
import html
import json
import math
import os
import shutil
import subprocess
import sys
import threading
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mock_gps import MockGPS  # noqa: E402

HERE = Path(__file__).resolve().parent
SAMPLE_ROUTE = HERE / "sample_route.json"
ACTIVE_ROUTE = HERE / "active_route.json"
DOWNLOADS = Path.home() / "storage" / "downloads"

ENTRY_TYPES = ("control", "info", "stop", "climb")
EARTH_R = 6371000.0
POINT_TOLERANCE_KM = 0.05  # a control/info is "passed" this far beyond it


# ---------------------------------------------------------------- geometry

def haversine_m(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R * math.asin(math.sqrt(a))


def _project_segment(lat, lon, a, b):
    """Project the point onto segment a-b. Returns (distance_m, fraction)."""
    k = math.cos(math.radians(lat)) * math.pi / 180 * EARTH_R
    m = math.pi / 180 * EARTH_R
    ax, ay = (a["lon"] - lon) * k, (a["lat"] - lat) * m
    bx, by = (b["lon"] - lon) * k, (b["lat"] - lat) * m
    dx, dy = bx - ax, by - ay
    seg2 = dx * dx + dy * dy
    t = 0.0 if seg2 == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / seg2))
    return math.hypot(ax + t * dx, ay + t * dy), t


def snap_to_track(track, lat, lon, last_km=None, window_km=3.0,
                  back_km=0.3, lost_m=500.0):
    """Snap a fix to the track, favouring positions just ahead of last_km.

    Candidate segments are limited to [last_km - back_km, last_km + window_km]
    and scored by distance plus a small per-km penalty for distance ahead and a
    larger one for going back, so out-and-back and figure-eight crossings do not
    jump to the other pass. If nothing in the window is within lost_m (or there
    is no history) the whole track is searched.
    Returns (km, distance_m) or None for an empty track.
    """
    if len(track) < 2:
        if track:
            p = track[0]
            return p["km"], haversine_m(lat, lon, p["lat"], p["lon"])
        return None

    def search(lo, hi):
        best = None
        for i in range(len(track) - 1):
            a, b = track[i], track[i + 1]
            if b["km"] < lo or a["km"] > hi:
                continue
            d, t = _project_segment(lat, lon, a, b)
            km = a["km"] + t * (b["km"] - a["km"])
            cost = d + km * 0.001  # tie-break towards the earlier pass
            if last_km is not None:
                delta = km - last_km
                cost += delta * 5.0 if delta >= 0 else -delta * 50.0
            if best is None or cost < best[0]:
                best = (cost, km, d)
        return best

    best = None
    if last_km is not None:
        best = search(last_km - back_km, last_km + window_km)
    if best is None or best[2] > lost_m:
        whole = search(-math.inf, math.inf)
        if best is None or whole[2] < best[2]:
            best = whole
    return best[1], best[2]


def point_at_km(track, km):
    """Interpolate (lat, lon, ele) at a distance along the track."""
    if not track:
        return None
    kms = [p["km"] for p in track]
    km = max(kms[0], min(kms[-1], km))
    i = bisect.bisect_right(kms, km)
    if i >= len(track):
        p = track[-1]
        return p["lat"], p["lon"], p.get("ele")
    if i == 0:
        p = track[0]
        return p["lat"], p["lon"], p.get("ele")
    a, b = track[i - 1], track[i]
    span = b["km"] - a["km"]
    t = 0 if span == 0 else (km - a["km"]) / span
    ele = None
    if a.get("ele") is not None and b.get("ele") is not None:
        ele = a["ele"] + t * (b["ele"] - a["ele"])
    return a["lat"] + t * (b["lat"] - a["lat"]), a["lon"] + t * (b["lon"] - a["lon"]), ele


# ---------------------------------------------------------------- loading

def _track_from_points(points):
    track, km, prev = [], 0.0, None
    for lat, lon, ele in points:
        if prev:
            km += haversine_m(prev[0], prev[1], lat, lon) / 1000.0
        track.append({"km": round(km, 3), "lat": lat, "lon": lon,
                      "ele": ele if ele is not None else 0})
        prev = (lat, lon)
    return track


def load_gpx(path):
    root = ET.parse(path).getroot()

    def local(el):
        return el.tag.rsplit("}", 1)[-1]

    def child_text(el, name):
        for c in el:
            if local(c) == name and c.text:
                return c.text.strip()
        return None

    points, waypoints, name = [], [], None
    for el in root.iter():
        tag = local(el)
        if tag == "trkpt":
            ele = child_text(el, "ele")
            points.append((float(el.get("lat")), float(el.get("lon")),
                           float(ele) if ele else None))
        elif tag == "wpt":
            waypoints.append((child_text(el, "name") or "Waypoint",
                              float(el.get("lat")), float(el.get("lon"))))
    for parent in root.iter():
        if local(parent) in ("trk", "metadata") and name is None:
            name = child_text(parent, "name")
    track = _track_from_points(points)
    features = []
    for wname, lat, lon in waypoints:
        snapped = snap_to_track(track, lat, lon)
        if snapped:
            features.append({"type": "control", "name": wname,
                             "dist": round(snapped[0], 2), "lat": lat, "lon": lon})
    features.sort(key=lambda f: f["dist"])
    return {"name": name or Path(path).stem,
            "length": round(track[-1]["km"], 1) if track else 0,
            "speeds": {"min": 14.3, "target": 16, "max": 30},
            "track": track, "features": features}


def load_json(path, route_index=None):
    data = json.loads(Path(path).read_text())
    routes = data["routes"] if isinstance(data, dict) and "routes" in data else [data]
    if not routes:
        raise ValueError("no routes in %s" % path)
    if route_index is None:
        route_index = next((i for i, r in enumerate(routes) if r.get("track")), 0)
    route = routes[min(route_index, len(routes) - 1)]
    route.setdefault("features", [])
    track = route.get("track") or []
    if not route.get("length") and track:
        route["length"] = round(track[-1]["km"], 1)
    return route


def load_route(path, route_index=None):
    path = Path(path)
    if path.suffix.lower() == ".gpx":
        return load_gpx(path)
    return load_json(path, route_index)


def discover_route(explicit=None, downloads=DOWNLOADS, active=ACTIVE_ROUTE,
                   sample=SAMPLE_ROUTE):
    """Returns the route file to use. active_route.json wins if newer than the
    newest download so start-line edits survive restarts."""
    if explicit:
        return Path(explicit)
    newest = None
    if Path(downloads).is_dir():
        candidates = list(Path(downloads).glob("audax_routes*.json"))
        candidates += list(Path(downloads).glob("*.gpx"))
        if candidates:
            newest = max(candidates, key=lambda p: p.stat().st_mtime)
    active = Path(active)
    if active.exists() and (newest is None or active.stat().st_mtime >= newest.stat().st_mtime):
        return active
    return newest or Path(sample)


# ---------------------------------------------------------------- features

def _feature_km(f, length):
    if "dist" in f:
        return float(f["dist"])
    if "dist_start" in f:
        return float(f["dist_start"])
    if f.get("type") == "end":
        return float(length)
    return 0.0


def normalise_event(f, length):
    """Map a route feature to (kind, start_km, end_km), or None to skip it."""
    t = f.get("type", "")
    if t == "start":
        return None
    start = _feature_km(f, length)
    end = float(f.get("dist_end", start))
    if t == "climb":
        kind = "climb"
    elif t == "info":
        kind = "info"
    elif t in ("receipt", "receipt_area", "stop"):
        kind = "stop"
    else:
        kind = "control"
    return kind, start, end


def parse_hhmm(s):
    try:
        h, m = str(s).split(":")[:2]
        h, m = int(h), int(m)
    except ValueError:
        return None
    return (h, m) if 0 <= h < 24 and 0 <= m < 60 else None


def sleep_hint(km_to_go, kind):
    if km_to_go is None:
        return 5
    if km_to_go <= 1 or (kind == "info" and km_to_go <= 5):
        return 1
    if km_to_go <= 5:
        return 2
    return 5


# ---------------------------------------------------------------- GPS

class TermuxGPS:
    """Reads the last fix via termux-location (piggybacks other apps' GPS)."""

    def __init__(self, cache_s=2.0, timeout=5):
        self.cache_s = cache_s
        self.timeout = timeout
        self._cache = None
        self._at = 0.0

    @staticmethod
    def available():
        return shutil.which("termux-location") is not None

    def get_fix(self):
        import time
        now = time.time()
        if self._cache is not None and now - self._at < self.cache_s:
            return self._cache
        try:
            out = subprocess.run(["termux-location", "-p", "gps", "-r", "last"],
                                 capture_output=True, text=True, timeout=self.timeout)
            d = json.loads(out.stdout)
            fix = {"lat": float(d["latitude"]), "lon": float(d["longitude"]),
                   "speed_kmh": max(0.0, float(d.get("speed") or 0.0)) * 3.6,
                   "age_s": float(d.get("elapsed_ms", 0)) / 1000.0}
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
            return self._cache
        self._cache, self._at = fix, now
        return fix


def make_gps(route_track, mock="auto", speed=20.0, speedup=1.0, lat=51.5, lon=-0.12):
    if mock == "auto" and TermuxGPS.available():
        return TermuxGPS()
    mode = "static" if mock == "static" else "route"
    return MockGPS(mode=mode, lat=lat, lon=lon, speed_kmh=speed, speedup=speedup,
                   point_at_km=lambda km: (lambda p: p and p[:2])(point_at_km(route_track, km)))


# ---------------------------------------------------------------- state

class AudaxState:
    def __init__(self, route, gps, active_path=ACTIVE_ROUTE):
        self.route = route
        self.gps = gps
        self.active_path = Path(active_path)
        self.lock = threading.RLock()
        self.km_done = 0.0
        self.have_fix = False
        self.last_time = None
        self.moving_s = 0.0
        self.start_km = None

    @property
    def track(self):
        return self.route.get("track") or []

    @property
    def length(self):
        return float(self.route.get("length") or 0)

    # -- progress
    def update_position(self, now=None):
        now = now or datetime.now()
        fix = self.gps.get_fix() if self.gps else None
        if not fix:
            return None
        if self.track:
            window = 3.0
            if self.last_time:
                window = max(3.0, (now - self.last_time).total_seconds() / 3600.0 * 45)
            snapped = snap_to_track(self.track, fix["lat"], fix["lon"],
                                    self.km_done if self.have_fix else None,
                                    window_km=min(window, 60.0))
            if snapped:
                self.km_done = snapped[0]
        if self.start_km is None:
            self.start_km = self.km_done
        if self.last_time and fix.get("speed_kmh", 0) >= 3:
            self.moving_s += (now - self.last_time).total_seconds()
        self.last_time = now
        self.have_fix = True
        return fix

    def moving_avg(self):
        if self.moving_s < 60 or self.start_km is None:
            return None
        return (self.km_done - self.start_km) / (self.moving_s / 3600.0)

    # -- status
    def events(self):
        out = []
        for idx, f in enumerate(self.route.get("features", [])):
            n = normalise_event(f, self.length)
            if n:
                out.append((idx, f) + n)
        out.sort(key=lambda e: e[3])
        return out

    def build_status(self, now=None):
        now = now or datetime.now()
        with self.lock:
            fix = self.update_position(now)
            km_done, total = self.km_done, self.length
            speed = round(fix["speed_kmh"], 1) if fix else 0.0
            avg = self.moving_avg()
            targets = self.route.get("speeds", {})
            pace = avg or (speed if speed >= 5 else None) or targets.get("target") or 20.0

            upcoming = []
            for idx, f, kind, start, end in self.events():
                passed = km_done > end + (POINT_TOLERANCE_KM if end == start else 0)
                if not passed:
                    upcoming.append((f, kind, start, end))

            def eta_of(km_to_go):
                return now + timedelta(hours=max(km_to_go, 0) / pace)

            def hhmm(dt):
                return dt.strftime("%H:%M")

            status = {
                "route": self.route.get("name", ""),
                "km_done": round(km_done, 1),
                "km_total": round(total, 1),
                "km_remaining": round(max(total - km_done, 0), 1),
                "speed_kmh": speed,
                "moving_avg_kmh": round(avg, 1) if avg else None,
                "gps_age_s": round(fix["age_s"]) if fix else None,
                "now": now.strftime("%H:%M"),
                "next_event": None,
                "upcoming_events": [],
                "recommended_sleep_mins": 5,
            }
            if not upcoming:
                return status

            f, kind, start, end = upcoming[0]
            to_go = max(start - km_done, 0)
            eta = eta_of(to_go)
            ev = {"name": f.get("name", ""), "type": kind,
                  "km_to_go": round(to_go, 1), "eta_time": hhmm(eta),
                  "closing_time": None, "time_in_hand_mins": None}
            closing = parse_hhmm(f.get("closing"))
            if closing:
                ev["closing_time"] = "%02d:%02d" % closing
                close_dt = now.replace(hour=closing[0], minute=closing[1], second=0, microsecond=0)
                if close_dt - eta < timedelta(hours=-12):
                    close_dt += timedelta(days=1)
                ev["time_in_hand_mins"] = round((close_dt - eta).total_seconds() / 60)
            if kind == "info":
                ev["question"] = f.get("question") or f.get("description") or f.get("name", "")
            if kind == "climb":
                length = end - start
                gain = f.get("elevation_end", 0) - f.get("elevation_start", 0) \
                    if "elevation_start" in f else f.get("gain_m", 0)
                ev["length_km"] = round(length, 1)
                ev["gain_m"] = round(gain)
                ev["avg_gradient_pct"] = round(100 * gain / (1000 * length), 1) if length else 0
                if "estimated_minutes" in f:
                    ev["estimated_minutes"] = f["estimated_minutes"]
            status["next_event"] = ev
            for f2, kind2, start2, _ in upcoming[1:4]:
                tg = max(start2 - km_done, 0)
                status["upcoming_events"].append({
                    "name": f2.get("name", ""), "type": kind2,
                    "km_to_go": round(tg, 1), "eta_time": hhmm(eta_of(tg))})
            status["recommended_sleep_mins"] = sleep_hint(to_go, kind)
            return status

    # -- editing
    def add_entry(self, kind, name, km, closing=None, lat=None, lon=None,
                  end_km=None, gain_m=None):
        if kind not in ENTRY_TYPES:
            raise ValueError("type must be one of %s" % ", ".join(ENTRY_TYPES))
        if not str(name).strip():
            raise ValueError("name is required")
        km = float(km)
        if km < 0 or (self.length and km > self.length + 0.5):
            raise ValueError("km must be between 0 and %s" % self.length)
        entry = {"type": kind, "name": str(name).strip()}
        if kind == "climb":
            end_km = float(end_km) if end_km not in (None, "") else km
            entry["dist_start"], entry["dist_end"] = km, end_km
            if gain_m not in (None, ""):
                entry["elevation_start"], entry["elevation_end"] = 0, float(gain_m)
                entry["gradient_max"] = "?"
        else:
            entry["dist"] = km
        if closing:
            parsed = parse_hhmm(closing)
            if not parsed:
                raise ValueError("closing time must be HH:MM")
            entry["closing"] = "%02d:%02d" % parsed
        if lat not in (None, "") and lon not in (None, ""):
            entry["lat"], entry["lon"] = float(lat), float(lon)
        else:
            pt = point_at_km(self.track, km)
            if pt:
                entry["lat"], entry["lon"] = round(pt[0], 6), round(pt[1], 6)
        with self.lock:
            feats = self.route.setdefault("features", [])
            feats.append(entry)
            feats.sort(key=lambda f: _feature_km(f, self.length)
                       if f.get("type") != "start" else -1)
            self.save()
        return entry

    def delete_entry(self, index):
        with self.lock:
            feats = self.route.get("features", [])
            if 0 <= index < len(feats):
                feats.pop(index)
                self.save()

    def save(self):
        tmp = self.active_path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"routes": [self.route]}))
        os.replace(tmp, self.active_path)


# ---------------------------------------------------------------- HTTP

PAGE = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Audax card</title><style>
body{{background:#000;color:#fff;font:20px sans-serif;margin:0;padding:12px}}
h1{{font-size:24px;margin:0 0 8px}} label{{display:block;margin-top:12px;font-weight:bold}}
input,select,button{{width:100%;box-sizing:border-box;font-size:22px;padding:12px;margin-top:4px;
background:#fff;color:#000;border:3px solid #ff0;border-radius:6px}}
button{{background:#ff0;font-weight:bold;margin-top:16px}}
.msg{{background:#0a0;padding:8px;margin:8px 0}} .err{{background:#c00;padding:8px;margin:8px 0}}
li{{margin:6px 0;border-bottom:1px solid #666;padding-bottom:6px}}
li form{{display:inline}} li button{{width:auto;font-size:16px;padding:4px 10px;margin:0 0 0 8px}}
</style></head><body><h1>{title}</h1>{msg}
<form method="post" action="/edit">
<label>Type<select name="type">{options}</select></label>
<label>Name / question<input name="name" required placeholder="Info 1: Postbox code"></label>
<label>Distance (km)<input name="km" type="number" step="0.1" min="0" inputmode="decimal" required></label>
<label>Closing time (HH:MM, optional)<input name="closing" type="time"></label>
<label>Climb end km (climb only)<input name="end_km" type="number" step="0.1" inputmode="decimal"></label>
<label>Climb gain m (climb only)<input name="gain_m" type="number" step="1" inputmode="numeric"></label>
<button type="submit">Add entry</button></form>
<h1 style="margin-top:24px">Card ({length} km)</h1><ul>{items}</ul></body></html>"""


def render_edit_page(state, msg="", error=False):
    items = []
    for i, f in enumerate(state.route.get("features", [])):
        km = _feature_km(f, state.length)
        extra = " closes %s" % f["closing"] if f.get("closing") else ""
        delete = ""
        if f.get("type") != "start":
            delete = ('<form method="post" action="/edit"><input type="hidden" name="action" '
                      'value="delete"><input type="hidden" name="index" value="%d">'
                      '<button>Delete</button></form>' % i)
        items.append("<li>%.1f km &middot; %s &middot; %s%s%s</li>" % (
            km, html.escape(str(f.get("type", ""))), html.escape(str(f.get("name", ""))),
            html.escape(extra), delete))
    banner = '<div class="%s">%s</div>' % ("err" if error else "msg", html.escape(msg)) if msg else ""
    return PAGE.format(
        title=html.escape(state.route.get("name", "Audax")), msg=banner,
        options="".join("<option value=%s>%s</option>" % (t, t.capitalize()) for t in ENTRY_TYPES),
        length=state.length, items="".join(items))


def make_handler(state):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def _send(self, code, body, ctype="application/json", headers=None):
            data = body.encode() if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/status.json":
                self._send(200, json.dumps(state.build_status(), separators=(",", ":")))
            elif path in ("/edit", "/"):
                q = parse_qs(urlparse(self.path).query)
                self._send(200, render_edit_page(state, q.get("msg", [""])[0]), "text/html")
            else:
                self._send(404, '{"error":"not found"}')

        def do_POST(self):
            if urlparse(self.path).path != "/edit":
                return self._send(404, '{"error":"not found"}')
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length).decode("utf-8", "replace")
            is_json = "json" in (self.headers.get("Content-Type") or "")
            try:
                if is_json:
                    form = json.loads(raw)
                else:
                    form = {k: v[0] for k, v in parse_qs(raw, keep_blank_values=True).items()}
                if form.get("action") == "delete":
                    state.delete_entry(int(form.get("index", -1)))
                    entry, msg = None, "Deleted"
                else:
                    entry = state.add_entry(
                        form.get("type", "control"), form.get("name", ""), form.get("km"),
                        form.get("closing"), form.get("lat"), form.get("lon"),
                        form.get("end_km"), form.get("gain_m"))
                    msg = "Added %s" % entry["name"]
            except (ValueError, TypeError, KeyError) as e:
                if is_json:
                    return self._send(400, json.dumps({"error": str(e)}))
                return self._send(400, render_edit_page(state, str(e), True), "text/html")
            if is_json:
                return self._send(200, json.dumps({"ok": True, "entry": entry}))
            self._send(303, "", "text/plain", {"Location": "/edit?msg=" + msg.replace(" ", "+")})

    return Handler


def build_state(args):
    path = discover_route(args.route)
    route = load_route(path, args.route_index)
    print("Route: %s (%s)" % (route.get("name"), path))
    gps = make_gps(route.get("track") or [], args.mock, args.mock_speed, args.mock_speedup)
    print("GPS: %s" % type(gps).__name__)
    state = AudaxState(route, gps)
    # Edits are always persisted to active_route.json, so a restart reloads them
    if Path(path).resolve() != ACTIVE_ROUTE.resolve():
        state.save()
    return state


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=int(os.environ.get("AUDAX_PORT", 8080)))
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--route", default=os.environ.get("AUDAX_ROUTE"))
    p.add_argument("--route-index", type=int,
                   default=int(os.environ["AUDAX_ROUTE_INDEX"]) if "AUDAX_ROUTE_INDEX" in os.environ else None)
    p.add_argument("--mock", choices=("auto", "route", "static"),
                   default=os.environ.get("AUDAX_MOCK", "auto"),
                   help="auto = termux-location if installed, else mock along route")
    p.add_argument("--mock-speed", type=float, default=20.0)
    p.add_argument("--mock-speedup", type=float, default=1.0)
    args = p.parse_args(argv)
    state = build_state(args)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(state))
    print("Serving on http://%s:%d  (edit: /edit, status: /status.json)" % (args.host, args.port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
