# audax-e-ink

Audax brevet navigation on a Pimoroni Badger 2040 W (MicroPython), with an optional
phone-side GPS & route server (Python stdlib only, runs in Termux) that feeds live
distance, ETA and time-in-hand over the phone's Wi-Fi hotspot.

```
audax.py            Badger app (offline route cards + live view)
audax_live.py       Wi-Fi (static IP) + HTTP fetch of /status.json
audax_config.py     SSID, static IP, server URL, sleep/refresh settings
audax_routes.json   Routes (export from stretchyboy/CycleTrainingPlanner)
phone_server/       server.py, mock_gps.py, start_audax.sh, sample_route.json
tests/              pytest suite (runs in Codespaces)
```

## Route JSON

`audax_routes.json` is `{"routes":[{name, length, speeds, features[], track[]}]}`.
Features: `start`, `climb` (`dist_start`, `dist_end`, `elevation_*`, optional
`estimated_minutes`), `info` / `receipt` /
`control` (`dist`), `receipt_area`, `end`. Optional `track` is
`[{"km","lat","lon","ele"}]` and enables GPS snapping; `.gpx` files also work. Entries added
at the start line carry `lat`/`lon` (interpolated from the track) and optional `closing` (`HH:MM`).
Offline mode on the Badger doesn't need `track`.

## Phone server

```
python3 phone_server/server.py [--port 8080] [--route file] [--mock auto|route|static]
```

* Route: `--route`, else the newest `~/storage/downloads/audax_routes*.json` / `*.gpx`
  (unless `phone_server/active_route.json` is newer), else the bundled sample.
* GPS: `termux-location -p gps -r last`; if missing (e.g. Codespaces) a mock GPS walks along the track.
* `GET /status.json` – compact status for the Badger (progress, speed, next event, upcoming, sleep hint).
  For climbs, `estimated_minutes` is forwarded to the Badger and shown with the climb length, gradient and gain.
* `GET/POST /edit` – start-line form; saved immediately to `phone_server/active_route.json`.
* Env vars: `AUDAX_PORT`, `AUDAX_ROUTE`, `AUDAX_ROUTE_INDEX`, `AUDAX_MOCK`.

## Poco M8 / Event-Morning Checklist

**One-off setup**
1. Install **Termux**, **Termux:API** and **Termux:Widget** from **F-Droid** (same signing key; not the restricted Play Store build).
2. In Termux: `pkg install python termux-api git`, then `termux-setup-storage`.
3. Clone/copy this repo, `chmod +x phone_server/start_audax.sh`, and copy it to `~/.shortcuts/` (or symlink) for a Termux:Widget home-screen shortcut.
4. Android Settings → Apps → **Termux:API** → Permissions → Location → **Allow all the time**.
5. HyperOS background survival, for **both Termux and BikeComputer Pro**: Autostart **on**; Battery saver → **No restrictions**; **Lock** each app in the Recents tray.
6. Export `audax_routes.json` from CycleTrainingPlanner to Downloads.

**Event morning**
1. Offline battery-saving mode: Mobile data **off** (or Airplane mode, then re-enable Wi-Fi hotspot) + Wi-Fi **Hotspot on** + GPS **on**.
2. Launch **BikeComputer Pro first** and start recording so GNSS stays warm.
3. Tap the **start_audax.sh** shortcut (or run `phone_server/start_audax.sh --edit` to also open the form). It takes a wake lock, prints the hotspot IP and `http://127.0.0.1:8080/edit`, and releases the lock on Ctrl+C/exit.
4. Add the brevet card's Info questions / controls / closing times in `/edit`.
5. Power the Badger; it joins the hotspot and shows the live view.

**Badger buttons**: `A` live refresh (full clean redraw), `C` toggle live/offline,
`Up`/`Down` browse offline features, `B` log time at the current feature.
If Wi-Fi or the server is unreachable the Badger shows the offline route card (“NO LIVE DATA”).

## Badger 2040 W configuration

Copy `audax.py`, `audax_live.py`, `audax_config.py` and `audax_routes.json` to the board and edit
`audax_config.py`: `WIFI_SSID`, `WIFI_PASSWORD`, and the static `STATIC_IP` / `GATEWAY` / `SERVER_URL`
(hotspot gateway is usually `192.168.43.1`; `start_audax.sh` prints the real one). A static IP skips DHCP,
so the radio is on ~2 s per wake. Ticks use fast partial refresh (`UPDATE_FAST`) with a full refresh every
`FULL_REFRESH_MINS` (20). On battery the board uses `badger2040.sleep_for(recommended_sleep_mins)`
(5 min > 5 km from the next event, 2 min within 5 km, 1 min within 1 km or ≤ 5 km of an Info question);
front buttons wake it. Battery detection uses the VBUS pin; set `SLEEP_MODE` to `"always"`/`"never"` to override.
This is untested on hardware here, so check the battery-detect and sleep behaviour on your board.

## Testing in Codespaces

```
pip install pytest   # or: python3 -m venv .venv && .venv/bin/pip install pytest
pytest tests
python3 phone_server/server.py --mock route --mock-speed 60   # then curl localhost:8080/status.json
```