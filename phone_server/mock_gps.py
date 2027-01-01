"""Mock GPS provider used when termux-location is unavailable (e.g. Codespaces)."""
import time


class MockGPS:
    """Returns a static fix, or steps along a route.

    point_at_km: callable(km) -> (lat, lon) | None, supplied by the server.
    mode "static": always the given lat/lon.
    mode "route": advances `speed_kmh * speedup` along the route in real time,
    or manually via set_km()/advance().
    """

    def __init__(self, mode="route", lat=51.5, lon=-0.12, point_at_km=None,
                 speed_kmh=20.0, speedup=1.0, start_km=0.0, clock=time.time):
        self.mode = mode
        self.lat = lat
        self.lon = lon
        self.point_at_km = point_at_km
        self.speed_kmh = speed_kmh
        self.speedup = speedup
        self.km = start_km
        self._clock = clock
        self._last = clock()
        self._manual = False

    def set_km(self, km):
        self.km = km
        self._manual = True
        self._last = self._clock()

    def advance(self, km):
        self.set_km(self.km + km)

    def get_fix(self):
        now = self._clock()
        if self.mode == "route" and self.point_at_km:
            if not self._manual:
                self.km += self.speed_kmh * self.speedup * (now - self._last) / 3600.0
            pt = self.point_at_km(self.km)
            if pt:
                self._last = now
                return {"lat": pt[0], "lon": pt[1], "speed_kmh": self.speed_kmh,
                        "age_s": 0.0, "mock": True}
        self._last = now
        return {"lat": self.lat, "lon": self.lon, "speed_kmh": 0.0,
                "age_s": 0.0, "mock": True}
