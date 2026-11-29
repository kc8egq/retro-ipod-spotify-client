# Changelog

Notable changes to the softbeardIpod project and to the device's configuration.
Device-side changes (things done on the Pi, not in this repo) are marked **[device]**.

## 2026-11-28 — Low-battery shutdown (MAX17048 fuel gauge)

### Added
- `Model/battery_gauge.py`: reads an Adafruit MAX17048 fuel gauge over I2C (charge %, cell voltage, charge rate) with `smbus2`. Returns nothing on a Mac or with no gauge connected, and keeps retrying, so the gauge can be plugged in later.
- Battery % in the menu header (`+` while charging), in the Wi-Fi icon's slot. That icon didn't show the real connection anyway.
- Graceful low-battery shutdown: after 3 readings in a row (30 s) at 5% or less, or 3.40 V or less, while not charging, the app shows "Battery low / Shutting down..." and runs `trigger_shutdown_and_halt.py`. The Witty Pi cuts the power once the Pi halts.

### Changed
- `power_monitor.py` no longer treats GPIO 4 as a battery signal. GPIO 4 is the Witty Pi button line, so a button press used to look like "battery low". The Witty Pi daemon still handles button shutdowns, which were confirmed graceful in the logs.
- `power_monitor.py` keeps running after a failed poll instead of stopping for good, and imports `RPi.GPIO` only when it is available, so the app starts on the Mac.

### To do when the gauge arrives
- Wire it: battery → gauge JST PH → charger board, and STEMMA QT → Pi 3V3/GND/SDA (GPIO 2)/SCL (GPIO 3). Check the battery plug polarity first.
- On the Pi: `~/env/bin/pip install smbus2`, then check `sudo i2cdetect -y 1` shows 0x36 next to the Witty Pi's chips.
- Check the header layout with the real ChicagoFLF font, and test a low-battery shutdown.

## 2026-11-28 — To-do fixes (branch `feature/todo-fixes`)

### Added
- Startup error screen: if the network is down, the clock is wrong or the Spotify login has expired, the app shows the reason on screen and retries every 15 s instead of crashing to a blank screen.
- `scripts/pi_tools/rtc_sync/`: boot task (`softbeard-rtc-sync.service`) that waits for network time after the Witty Pi has set the clock, then writes it into the Witty Pi RTC so drift corrects itself. **[device]** installed and enabled.

### Changed
- `clickwheel/click.c`: no haptic buzz while the hold switch (GPIO 22) is on; main loop sleeps instead of busy-waiting (CPU use dropped from ~106% to ~10%). Rebuilt binary committed.
- The 5-second playback poll survives network/auth errors instead of stopping for good.
- `TROUBLESHOOTING.md`: blank-screen check (screenshot X) and the `xrandr` off/on panel re-init.
- **[device]** Removed the temporary DHCP/Wi-Fi debug logging from `/etc/NetworkManager/conf.d/99-softbeard-wifi.conf` (power save stays off).

### Tested on the device
- Startup error screen: clock set back a year → "Clock is wrong", retried every 15 s without flashing the menu, recovered on its own once the clock was fixed.
- Hold switch: no scrolling and no haptic while on.
- RTC sync ran on each reboot.

### Known issues
- After one reboot the SPI panel stayed blank while the app was drawing the menu; an `xrandr` off/on re-init brought it back (see `TROUBLESHOOTING.md`). Cause unknown — watch for a repeat.

## 2026-11-28 — Recovery: no SSH / blank screen

Full write-up with commands: [TROUBLESHOOTING.md](TROUBLESHOOTING.md#incident-2026-11-28--no-ssh-blank-screen-haptics-still-working).

### Added
- `TROUBLESHOOTING.md` — health checks, incident write-up, handy commands.
- `scripts/pi_tools/` helper scripts (tracked; the rest of `scripts/` and `scripts/pi_tools/venv/` stay ignored):
  - `sd_settings_check.py` — read Wi-Fi profiles, users and SSH settings straight off the SD card from a Mac (read-only, passwords masked).
  - `pi_network_check.sh` — on-Pi Wi-Fi / IP / DHCP / power / SSH health report (read-only).
  - `set_wifi_on_card.sh` — change the saved Wi-Fi SSID/password via the boot partition (one-shot boot script).
  - `wifi_fix_on_card.sh` — turn Wi-Fi power saving off and enable DHCP debug logging via the boot partition.
  - `spotify_reauth.py` — sign the Pi back in to Spotify when the refresh token has expired.

### Changed
- Click-wheel data pin moved GPIO 25 → 27 (`click.c`) and wheel-lock pin GPIO 12 → 22 (`power_monitor.py`); the tracked `clickwheel/click` binary is now the Pi's working pin-27 build. (Wiring work from Dec 2025, committed now.)
- `trigger_shutdown_and_halt.py` releases GPIO pins before halting, and halts even if the app isn't running.
- `softbeardIpod_app.py`: `main()` passes the presenter explicitly; PowerMonitor starts once; removed a duplicated `update_app_state_from_gpio`.
- `CLAUDE.md` updated for the Witty Pi 4, networking setup, log locations and `scripts/pi_tools/`.
- **[device]** Wi-Fi power saving disabled: `powersave=2` in the `preconfigured` NetworkManager profile, plus `/etc/NetworkManager/conf.d/99-softbeard-wifi.conf`.
- **[device]** `systemd-timesyncd` enabled; system clock synced to network time.
- **[device]** Witty Pi 4 RTC set to the correct time (was ~1 year behind, so every boot came up dated 2025-12-10).
- **[device]** New Spotify login saved to `token_cache.json` (old refresh token had expired).

### Fixed
- Pi could not get an IP address (dropped every 10–25 s after joining Wi-Fi) — router 2.4 GHz radio was half-hung; resolved by a router restart, with power saving turned off on the Pi.
- Blank screen at startup — app crashed on `certificate is not yet valid` (wrong clock), then `Refresh token expired`; resolved by the clock fix and Spotify re-auth.

### Known issues (all addressed in the to-do fixes above)
- App exits on a network/auth error at startup instead of showing a message, leaving a blank screen.
- Witty Pi daemon turns NTP off at each boot and trusts its RTC; if the RTC drifts or loses power, the date will be wrong again.
- Wheel lock (hold switch, GPIO 22) stops scrolling, but the haptic still fires: the pulse comes from `clickwheel/click.c`, which doesn't know about the lock.
