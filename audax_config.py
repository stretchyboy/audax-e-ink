# Live-update settings for the Badger 2040 W. Copy values to suit your phone.
WIFI_SSID = "PocoM8"          # phone hotspot name
WIFI_PASSWORD = ""

# Static IP skips DHCP negotiation, keeping the radio on for ~2s per wake.
# The phone is the hotspot gateway (usually 192.168.43.1 on Android).
STATIC_IP = "192.168.43.200"
NETMASK = "255.255.255.0"
GATEWAY = "192.168.43.1"
DNS = "192.168.43.1"

SERVER_URL = "http://192.168.43.1:8080/status.json"

LIVE_ENABLED = True
CONNECT_TIMEOUT_S = 8
HTTP_TIMEOUT_S = 3

# "auto" = deep sleep only when running from the battery, "always"/"never" to force.
SLEEP_MODE = "auto"
DEFAULT_SLEEP_MINS = 5
RETRY_SLEEP_MINS = 5          # when the phone is unreachable
FULL_REFRESH_MINS = 20        # clean full refresh interval (15-30 min)
