# softbeardIpod — Project Context & Rules

## Overview
Custom hardware retro iPod-styled Spotify client running on a Raspberry Pi Zero W 2.
- **Hardware:** Raspberry Pi Zero W 2, Raspberry Pi OS with Openbox (fullscreen X11, no desktop environment), Adafruit PiTFT display, Witty Pi 4 power board (replaced the Adafruit PowerBoost 1000C), 32-bit Apple clickwheel interface + haptic motor.
- **Witty Pi 4:** its daemon (`wittypi.service`, plus `uwi.service` web UI, installed in `~/wittypi`) uses GPIO 4 as the shutdown/button line and GPIO 17 for SYS_UP. At every boot it sets the system clock from its RTC and turns NTP off, so the RTC must hold the correct time (see `TROUBLESHOOTING.md`).
- **Networking:** NetworkManager profile `preconfigured`, 2.4 GHz only, Wi-Fi power saving off. Device hostname `softbeardIpod.local`.
- **Dev vs. Target:** Developed on macOS (`Darwin` inside a Python `venv`, `320x240` window at `SCALE = 0.3`) and synced to the Raspberry Pi SD card (`winfo_screenheight() / 930` fullscreen on Linux). Guard Linux-only imports (`RPi.GPIO`, `dbus`, `gi`, `bluetoothctl`).

## Architecture & Key Files
- `clickwheel/click.c`: C daemon using `pigpio`. Compiled with `gcc -Wall -pthread -o click click.c -lpigpio -lrt` and run via `sudo ./click`. Reads `CLOCK_PIN` (GPIO 23) and `DATA_PIN` (GPIO 27), pulses `HAPTIC_PIN` (GPIO 26), and broadcasts 3-byte UDP packets `[button_id, button_state, wheel_position]` on port `9090`. The compiled ARM binary `clickwheel/click` is tracked in git — rebuild it on the Pi after changing `click.c`. The haptic pulse is fired here, independent of the app's wheel lock.
- `start_retro-ipod-spotify-client.sh`: Launched from the Openbox autostart; starts `clickwheel/click` and `softbeardIpod_app.py`, logging to `/tmp/start_retro-ipod-spotify-client_debug.log` (app log: `/tmp/softbeardIpod_app/softbeardIpod_app.log`).
- `softbeardIpod_app.py`: Main Tkinter entry point. Polls UDP socket every 50ms via `select`, polls Spotify state every 5000ms, handles `SIGINT`/`SIGTERM`.
- `power_monitor.py`: Daemon thread watching `WHEEL_LOCK_PIN` (GPIO 22 / BCM) every 1 s and the MAX17048 fuel gauge (`Model/battery_gauge.py`, I2C bus 1 address 0x36, shared with the Witty Pi) every 10 s. Callback `(wheel_lock_state, battery_reading, battery_low)` goes to the UI thread via `app.after_idle()`. `battery_low` fires once after 3 readings in a row at <=5% or <=3.40 V while not charging; the app then shows "Battery low" and spawns `trigger_shutdown_and_halt.py`. GPIO 4 is the Witty Pi's button line and is NOT a battery signal. The battery % takes the Wi-Fi icon's slot in the menu header.
- `trigger_shutdown_and_halt.py`: Sends `SIGTERM` to `softbeardIpod_app.py` so `on_app_close()` renders `ShutdownFrame` (`"Shutting down..."`), waits 4 seconds, then runs `sudo shutdown -h now`.
- `View/view.py` & `View/view_pages.py`: Monochrome Tkinter UI (`SPOT_GREEN` on `SPOT_BLACK`, `ChicagoFLF` fonts). `SettingsPage` parses `bluetoothctl devices`.
- `Presenter/app_presenter.py`: MVP presenter mediating between `tkinterApp` frames (`ISpotifyView`) and services.
- `Model/spotify_service.py`, `Model/playback_service.py`, `Model/app_state.py`: `Spotipy` with `SpotifyPKCE` and `FileCacheHandler`.
- `scripts/pi_tools/`: recovery/diagnostic helpers (SD-card reader, network check, Wi-Fi and power-save fixes via the boot partition, Spotify re-auth). See `TROUBLESHOOTING.md`.

## Strict Rules
1. **Never access, print, or request `.env` or `token_cache.json`.** If environment variable names are needed, ask the user or check `.env.example` / code references (`os.getenv(...)`).
2. **Thread safety:** Never touch Tkinter widgets or `app.after()` directly from background threads; always marshal via `app.after_idle()`.
3. **MVP boundaries:** Keep Spotify API calls and subprocess/Bluetooth logic out of Tkinter View classes.
4. **SD Card / Rootfs awareness:** If inspecting the mounted Raspberry Pi SD card (`/Volumes/rootfs/...`), remember that Linux system paths (`/etc/systemd/system/...`, Openbox autostart, `/boot/config.txt`) live relative to the SD card mount root, not macOS `/`.
