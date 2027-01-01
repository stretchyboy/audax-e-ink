import time
import network
import machine
import audax_config as cfg


def on_battery():
    """True when running from the JST battery (no USB VBUS)."""
    if cfg.SLEEP_MODE == "always":
        return True
    if cfg.SLEEP_MODE == "never":
        return False
    for name in ("is_usb_powered", "is_usb_connected", "is_connected_to_power"):
        try:
            probe = getattr(__import__("badger2040"), name)
            return not probe()
        except (AttributeError, NameError, OSError, RuntimeError):
            pass
    try:
        return machine.Pin("VBUS", machine.Pin.IN).value() == 0
    except Exception:
        # When no power probe is available, assume JST battery by default.
        # Set SLEEP_MODE="never" on USB-only test boards.
        return True


def _connect():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.ifconfig((cfg.STATIC_IP, cfg.NETMASK, cfg.GATEWAY, cfg.DNS))
    wlan.connect(cfg.WIFI_SSID, cfg.WIFI_PASSWORD)
    deadline = time.time() + cfg.CONNECT_TIMEOUT_S
    while not wlan.isconnected():
        if time.time() > deadline:
            return wlan, False
        time.sleep_ms(100)
    return wlan, True


def _get(url):
    try:
        import usocket
        usocket.setdefaulttimeout(cfg.HTTP_TIMEOUT_S)
    except (ImportError, AttributeError):
        pass
    try:
        import urequests
    except ImportError:
        from urllib import urequest
        import json
        with urequest.urlopen(url) as r:
            return json.loads(r.read())
    try:
        r = urequests.get(url, timeout=cfg.HTTP_TIMEOUT_S)
    except TypeError:
        r = urequests.get(url)
    try:
        return r.json()
    finally:
        r.close()


def fetch_status():
    """Connect, fetch /status.json and switch the radio off. None on failure."""
    wlan = None
    try:
        wlan, ok = _connect()
        if not ok:
            return None
        return _get(cfg.SERVER_URL)
    except Exception as e:
        print("live fetch failed:", e)
        return None
    finally:
        if wlan:
            try:
                wlan.disconnect()
                wlan.active(False)
            except Exception:
                pass
