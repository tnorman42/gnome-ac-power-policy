#!/usr/bin/env python3
"""
Event-driven AC/Battery power policy daemon for GNOME (zero polling, zero sudo).

Listens to org.freedesktop.UPower's OnBattery property over the system D-Bus:
  - On AC      -> powerprofilesctl set <ac-profile>      + GNOME idle-dim false
  - On Battery -> powerprofilesctl set <battery-profile> + GNOME idle-dim true
"""

from __future__ import annotations

import argparse
import shutil
import signal
import subprocess
import sys

import gi

gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

try:
    gi.require_version("GLibUnix", "2.0")
    from gi.repository import GLibUnix

    _unix_signal_add = GLibUnix.signal_add
except (ImportError, ValueError):
    _unix_signal_add = GLib.unix_signal_add

CMD_TIMEOUT_SEC = 15


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Auto-switch GNOME power profile and idle-dim on AC/battery changes."
    )
    parser.add_argument(
        "--ac-profile",
        default="balanced",
        choices=("performance", "balanced", "power-saver"),
        help="powerprofilesctl profile when on AC power (default: balanced)",
    )
    parser.add_argument(
        "--battery-profile",
        default="power-saver",
        choices=("performance", "balanced", "power-saver"),
        help="powerprofilesctl profile when on battery (default: power-saver)",
    )
    parser.add_argument(
        "--no-idle-dim",
        action="store_true",
        help="Do not modify GNOME org.gnome.settings-daemon.plugins.power idle-dim",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Log intended transitions without running powerprofilesctl or gsettings",
    )
    return parser.parse_args(argv)


def run_cmd(cmd: list[str], dry_run: bool) -> None:
    if dry_run:
        print(f"  [dry-run] {' '.join(cmd)}", flush=True)
        return
    if shutil.which(cmd[0]) is None:
        print(f"  Warning: {cmd[0]} not found in PATH; skipping", file=sys.stderr, flush=True)
        return
    try:
        res = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            timeout=CMD_TIMEOUT_SEC,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        print(f"  Warning: {' '.join(cmd)} failed: {exc}", file=sys.stderr, flush=True)
        return
    if res.returncode != 0:
        msg = (res.stderr or res.stdout or "").strip()
        print(f"  Warning: {' '.join(cmd)} exited {res.returncode}: {msg}", file=sys.stderr, flush=True)


def apply_policy(on_battery: bool, args: argparse.Namespace) -> None:
    profile = args.battery_profile if on_battery else args.ac_profile
    idle_dim = "true" if on_battery else "false"
    state = "Battery" if on_battery else "AC"
    if args.no_idle_dim:
        print(f"Power state: {state} -> profile={profile}", flush=True)
    else:
        print(f"Power state: {state} -> profile={profile}, idle-dim={idle_dim}", flush=True)

    run_cmd(["powerprofilesctl", "set", profile], args.dry_run)
    if not args.no_idle_dim:
        run_cmd(
            ["gsettings", "set", "org.gnome.settings-daemon.plugins.power", "idle-dim", idle_dim],
            args.dry_run,
        )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    loop = GLib.MainLoop()

    try:
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        proxy = Gio.DBusProxy.new_sync(
            bus,
            Gio.DBusProxyFlags.NONE,
            None,
            "org.freedesktop.UPower",
            "/org/freedesktop/UPower",
            "org.freedesktop.UPower",
            None,
        )
    except GLib.Error as exc:
        print(f"ERROR: Could not connect to UPower on system D-Bus: {exc.message}", file=sys.stderr, flush=True)
        return 1

    last_on_battery: list[bool | None] = [None]

    def sync_state(on_battery: bool) -> None:
        if last_on_battery[0] is on_battery:
            return
        last_on_battery[0] = on_battery
        apply_policy(on_battery, args)

    def sync_from_cache(warn_missing: bool = False) -> None:
        val = proxy.get_cached_property("OnBattery")
        if val is not None:
            sync_state(bool(val.unpack()))
        elif warn_missing:
            print("Waiting for UPower OnBattery property...", file=sys.stderr, flush=True)

    sync_from_cache(warn_missing=True)

    def on_properties_changed(_proxy, changed_variant, _invalidated):
        changed = changed_variant.unpack()
        if "OnBattery" in changed:
            sync_state(bool(changed["OnBattery"]))

    def on_name_owner_changed(_proxy, _pspec):
        if proxy.get_name_owner() is not None:
            sync_from_cache()

    proxy.connect("g-properties-changed", on_properties_changed)
    proxy.connect("notify::g-name-owner", on_name_owner_changed)

    def handle_stop(*_args):
        loop.quit()
        return GLib.SOURCE_REMOVE

    _unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, handle_stop)
    _unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, handle_stop)

    loop.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
