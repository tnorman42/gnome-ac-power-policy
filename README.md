# gnome-ac-power-policy

> `tnorman42` (Tim Norman) is a 50-something-year-old curmudgeon of a software engineer (founder, ex-Google, blah blah blah) who is enjoying pushing his AI agents to their limits. This repo is co-developed with Google Antigravity (Gemini) and reviewed by Tim.

Tiny, event-driven GNOME user daemon (zero polling, zero `sudo`) that automatically switches power profiles and screen idle-dimming whenever you plug or unplug AC power.

## What It Does

Listens to `org.freedesktop.UPower`'s `OnBattery` property over the system D-Bus:
- **On AC:** `powerprofilesctl set balanced` + GNOME `idle-dim = false`
- **On Battery:** `powerprofilesctl set power-saver` + GNOME `idle-dim = true`

Applies the current state immediately at login, handles UPower restarts cleanly without clobbering manual profile overrides while AC state is unchanged, and reacts instantaneously on plug/unplug with zero background polling.

## Applicability

- **Tested on:** Apple `MacBook10,1` (2017 12-inch MacBook), Ubuntu 26.04.1 LTS, GNOME Shell 50 (Wayland).
- **Expected to apply to:** Any Linux laptop running GNOME with `upower`, `power-profiles-daemon` (or `tuned-ppd`), a `systemd` user session, and `python3-gi`. *Only `MacBook10,1` on Ubuntu 26.04 has been directly tested so far.*

## Requirements

- `python3` (3.8+) with PyGObject (`python3-gi` on Debian/Ubuntu, `python3-gobject` on Fedora, `python-gobject` on Arch)
- `upower` and a `systemd` user session
- `powerprofilesctl` (`power-profiles-daemon` or `tuned-ppd`)
- `gsettings` (standard on GNOME)

## Install (No `sudo` Needed)

```bash
git clone https://github.com/tnorman42/gnome-ac-power-policy.git
cd gnome-ac-power-policy
./install.sh
```

## Customization

Create a systemd drop-in override (survives upgrades when re-running `./install.sh`):

```bash
systemctl --user edit gnome-ac-power-policy.service
```

Include a blank `ExecStart=` line first to clear the default command, then your customized options:

```ini
[Service]
ExecStart=
ExecStart=%h/.local/bin/gnome-ac-power-policy --ac-profile performance
```

Then restart the service:

```bash
systemctl --user restart gnome-ac-power-policy.service
```

Supported CLI flags (note: `performance` requires hardware/driver support — check `powerprofilesctl list`):

```text
--ac-profile {performance,balanced,power-saver}       (default: balanced)
--battery-profile {performance,balanced,power-saver}  (default: power-saver)
--no-idle-dim                                         (leave GNOME idle-dim untouched)
--dry-run                                             (log without changing settings)
```

View logs:

```bash
journalctl --user -u gnome-ac-power-policy.service -n 20
```

## Uninstall

```bash
./uninstall.sh
```

GNOME `idle-dim` remains at its last-applied value; to restore GNOME's default, run:

```bash
gsettings reset org.gnome.settings-daemon.plugins.power idle-dim
```

## License

Dedicated to the public domain under **CC0 1.0 Universal** ([LICENSE](LICENSE)). No rights reserved; no attribution required.
