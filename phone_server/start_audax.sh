#!/data/data/com.termux/files/usr/bin/bash
# One-tap Audax start for Termux (also usable as a Termux:Widget shortcut).
# Usage: start_audax.sh [--edit] [extra server.py args, e.g. --route file.gpx]
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${AUDAX_PORT:-8080}"

OPEN_EDIT=0
ARGS=()
for a in "$@"; do
  if [ "$a" = "--edit" ]; then OPEN_EDIT=1; else ARGS+=("$a"); fi
done

have() { command -v "$1" >/dev/null 2>&1; }

cleanup() {
  have termux-wake-unlock && termux-wake-unlock
  echo "Stopped; wake lock released."
}
trap cleanup EXIT
trap 'exit 130' INT TERM

have termux-wake-lock && termux-wake-lock

# Hotspot gateway: the phone's own address on the hotspot interface
IP=""
if have ip; then
  IP=$(ip -4 addr show 2>/dev/null | awk '/inet 192\.168\.(43|[0-9]+)\.1\//{sub(/\/.*/,"",$2); print $2; exit}')
  [ -z "$IP" ] && IP=$(ip route 2>/dev/null | awk '/192\.168\.[0-9]+\.0\/24/{for(i=1;i<=NF;i++) if($i=="src"){print $(i+1); exit}}')
fi
if [ -z "$IP" ] && have ifconfig; then
  IP=$(ifconfig 2>/dev/null | awk '/inet 192\.168\./{print $2; exit}')
fi

echo "=== Audax server ==="
echo "Badger URL : http://${IP:-192.168.43.1}:${PORT}/status.json"
[ -z "$IP" ] && echo "(hotspot IP not detected - turn the Wi-Fi hotspot on; 192.168.43.1 is the usual default)"
echo "Edit card  : http://127.0.0.1:${PORT}/edit"

if [ "$OPEN_EDIT" = 1 ] && have termux-open-url; then
  (sleep 2; termux-open-url "http://127.0.0.1:${PORT}/edit") &
fi

python3 "$DIR/server.py" --port "$PORT" "${ARGS[@]}"
