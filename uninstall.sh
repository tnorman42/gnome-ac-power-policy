#!/usr/bin/env bash
# Uninstall gnome-ac-power-policy user service.
set -euo pipefail

if [[ "${EUID}" -eq 0 ]]; then
  echo "Run as your normal desktop user (without sudo)." >&2
  exit 1
fi

UNIT_DIR="${XDG_CONFIG_HOME:-${HOME}/.config}/systemd/user"

systemctl --user disable --now gnome-ac-power-policy.service 2>/dev/null || true
systemctl --user reset-failed gnome-ac-power-policy.service 2>/dev/null || true
rm -rf "${UNIT_DIR}/gnome-ac-power-policy.service.d"
rm -f \
  "${UNIT_DIR}/gnome-ac-power-policy.service" \
  "${HOME}/.local/bin/gnome-ac-power-policy"
systemctl --user daemon-reload 2>/dev/null || true

echo "Removed gnome-ac-power-policy."
echo "Note: to reset GNOME idle-dim to default, run:"
echo "  gsettings reset org.gnome.settings-daemon.plugins.power idle-dim"
