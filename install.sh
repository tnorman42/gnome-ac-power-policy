#!/usr/bin/env bash
# Install gnome-ac-power-policy as a per-user systemd service (no sudo needed).
set -euo pipefail

if [[ "${EUID}" -eq 0 ]]; then
  echo "Run as your normal desktop user (without sudo)." >&2
  exit 1
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
UNIT_DIR="${XDG_CONFIG_HOME:-${HOME}/.config}/systemd/user"

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 is required." >&2
  exit 1
fi

if ! command -v systemctl >/dev/null 2>&1; then
  echo "ERROR: systemctl (systemd user session) is required." >&2
  exit 1
fi

if ! python3 -c "import gi; gi.require_version('Gio', '2.0'); gi.require_version('GLib', '2.0'); from gi.repository import Gio, GLib" 2>/dev/null; then
  echo "ERROR: Python GObject Introspection bindings missing (install python3-gi / python3-gobject / python-gobject)." >&2
  exit 1
fi

if ! command -v powerprofilesctl >/dev/null 2>&1; then
  echo "ERROR: powerprofilesctl not found (install power-profiles-daemon or tuned-ppd)." >&2
  exit 1
fi

if ! command -v gsettings >/dev/null 2>&1; then
  echo "Warning: gsettings not found; GNOME idle-dim changes will be skipped (consider --no-idle-dim)." >&2
fi

install -Dm755 "${SCRIPT_DIR}/gnome-ac-power-policy.py" \
  "${HOME}/.local/bin/gnome-ac-power-policy"
install -Dm644 "${SCRIPT_DIR}/gnome-ac-power-policy.service" \
  "${UNIT_DIR}/gnome-ac-power-policy.service"

systemctl --user daemon-reload
systemctl --user enable gnome-ac-power-policy.service
systemctl --user restart gnome-ac-power-policy.service
systemctl --user status gnome-ac-power-policy.service --no-pager -n 5
