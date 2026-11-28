# Changelog

Notable changes to the softbeardIpod project and to the device's configuration.
Device-side changes (things done on the Pi, not in this repo) are marked **[device]**.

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

### Known issues
- App exits on a network/auth error at startup instead of showing a message, leaving a blank screen.
- Witty Pi daemon turns NTP off at each boot and trusts its RTC; if the RTC drifts or loses power, the date will be wrong again.
- Wheel lock (hold switch, GPIO 22) stops scrolling, but the haptic still fires: the pulse comes from `clickwheel/click.c`, which doesn't know about the lock.
