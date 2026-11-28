# Troubleshooting

Field notes for getting the softbeardIpod (Raspberry Pi Zero 2 W + Witty Pi 4) back online.
Each entry lists the symptoms, what the cause turned out to be, and the exact commands that fixed it.

Helper scripts referenced here live in `scripts/pi_tools/` (tracked in git; its `venv/` is not — recreate it with `python3 -m venv venv && ./venv/bin/pip install ext4`).

---

## Quick health check

Run from the Mac:

```bash
ssh softbeardIpod.local
```

```bash
scp scripts/pi_tools/pi_network_check.sh softbeardIpod.local:~ && ssh softbeardIpod.local 'bash ~/pi_network_check.sh'
```

What "healthy" looks like:

| Check | Expected |
|---|---|
| `wlan0` | `connected:preconfigured`, has a `192.168.50.x` address |
| power save | `off` |
| disconnects this boot | `0` |
| `throttled` | `0x0` (no undervoltage) |
| Local time | today's real date (not Dec 2025) |

App logs on the Pi:

```bash
ssh softbeardIpod.local 'tail -40 /tmp/start_retro-ipod-spotify-client_debug.log; tail -40 /tmp/softbeardIpod_app/softbeardIpod_app.log'
```

If `softbeardIpod_app.py` is missing from `ps` but `clickwheel/click` is running, the app crashed at startup:
haptics work, screen stays blank. Read the start log for the traceback.

**Screen blank but the app is running?** Take a screenshot of what X is drawing:

```bash
ssh softbeardIpod.local 'sudo env DISPLAY=:0 XAUTHORITY=/home/kennethsebastian/.Xauthority /home/kennethsebastian/env/bin/python -c "from PIL import ImageGrab; ImageGrab.grab(xdisplay=\":0\").save(\"/tmp/screen.png\")"' && scp softbeardIpod.local:/tmp/screen.png .
```

If the screenshot shows the menu, the SPI panel (ST7789) has lost its init state. Re-send it the
start-up sequence (seen 2026-11-28, fixed it without a reboot):

```bash
ssh softbeardIpod.local 'X="sudo env DISPLAY=:0 XAUTHORITY=/home/kennethsebastian/.Xauthority"; $X xrandr --output Unknown19-1 --off; sleep 2; $X xrandr --output Unknown19-1 --auto'
```

If that doesn't help, check whether the backlight is lit: lit but no picture → loose ribbon/SPI/DC wire;
completely dark → panel power or backlight (GPIO 18) wiring.

---

## Incident: 2026-11-28 — no SSH, blank screen, haptics still working

### Symptoms

- `ssh softbeardIpod` → `Operation timed out`.
- The Pi appeared on the router's client list, then dropped off, over and over.
- Green LED on; turning the wheel gave haptic feedback, but the screen was blank.

### Root causes (three separate problems)

1. **Wi-Fi never got an IP address.** The Pi associated and passed the WPA handshake, then dropped
   10–25 s later before DHCP finished, and repeated forever. The router log showed several other
   2.4 GHz devices flapping the same way, so the **router's 2.4 GHz radio was half-hung**.
   Wi-Fi power saving was also enabled on the Pi (a known cause of missed DHCP replies on the
   Pi's Broadcom chip).
2. **Clock stuck at 2025-12-10.** The Witty Pi 4 copies its RTC into the system clock at every boot
   (and turns NTP off). Its RTC was ticking but set ~1 year behind, so every boot came up in Dec 2025.
3. **App crashed at startup → blank screen.** Because of the wrong date, Spotify's TLS certificate
   looked "not yet valid" (`SSLCertVerificationError: certificate is not yet valid`). Once the clock
   was fixed, the saved Spotify login was too old (`invalid_grant: Refresh token expired`).

Theories that were checked and **ruled out**: GPIO-4 low-battery shutdown loop, read-only root
filesystem, worn-out SD card, undervoltage, wrong Wi-Fi password, weak signal / iPod case blocking the antenna.

### Fix, step by step

#### 1. Read the SD card from the Mac (diagnosis without network)

macOS can't mount ext4, so the card's Linux partition was read with a read-only Python reader:

```bash
cd scripts/pi_tools
python3 -m venv venv && ./venv/bin/pip install ext4
sudo ./venv/bin/python -I sd_settings_check.py            # Wi-Fi profiles (passwords masked), users, SSH config
```

The systemd journal was pulled off the card and decoded; it showed the handshake succeeding and
DHCP never completing (`CTRL-EVENT-DISCONNECTED ... locally_generated=1`).

#### 2. Confirm signal strength from the router

ASUS router → **System Log → Wireless Log**: the Pi (`D8:3A:DD:...`) showed RSSI −56 dBm at 3 ft —
signal was fine, which ruled out the antenna/case.

#### 3. Turn Wi-Fi power saving off (via the boot partition, no network needed)

With the SD card in the Mac:

```bash
cd scripts/pi_tools && ./wifi_fix_on_card.sh
```

This adds a one-shot `systemd.run=` option to `cmdline.txt`. On the next boot the Pi restores
`cmdline.txt`, sets `powersave=2` (off) in the `preconfigured` NetworkManager profile, adds
`/etc/NetworkManager/conf.d/99-softbeard-wifi.conf` (power save off + DHCP debug logging),
writes `bootfs/wifi_fix.log`, and reboots normally.

(If the Wi-Fi password ever needs changing the same way: `./set_wifi_on_card.sh`.)

#### 4. Restart the router

The Mac itself was losing pings to `192.168.50.1` and couldn't reach the internet. After a router
restart the Pi got its address (`192.168.50.148`) with zero disconnects.

#### 5. Fix the clock (on the Pi, over SSH)

```bash
sudo systemctl unmask systemd-timesyncd
sudo systemctl enable --now systemd-timesyncd
sudo timedatectl set-ntp true
timedatectl            # wait for "System clock synchronized: yes"
```

Then save the correct time into the Witty Pi RTC so it survives reboots:

```bash
cd ~/wittypi && sudo bash -c '. ./utilities.sh; system_to_rtc; get_rtc_time'
sudo fake-hwclock save
```

Note: after each boot `timedatectl` shows NTP "inactive" again — the Witty Pi daemon turns it off
and sets the clock from its RTC. That's fine as long as the RTC is correct.

#### 6. Sign in to Spotify again

Run **from the Mac's Terminal** (not from inside an SSH session on the Pi):

```bash
scp scripts/pi_tools/spotify_reauth.py softbeardIpod.local:~
```

```bash
ssh -t softbeardIpod.local 'cd ~/retro-ipod-spotify-client && /home/kennethsebastian/env/bin/python ~/spotify_reauth.py'
```

1. Cmd-click the printed `accounts.spotify.com` link and approve.
2. Safari lands on "Can't connect to 127.0.0.1" — expected.
3. Copy the **whole** address bar (`http://127.0.0.1:9090/callback?code=...`) and paste it at the
   `Enter the URL you were redirected to:` prompt.
4. Expect `Signed in to Spotify as: ...`. The code is single-use and tied to that run —
   if it fails, rerun the helper and use the new link.

Then reboot:

```bash
ssh softbeardIpod.local 'sudo reboot'
```

#### Result

App started cleanly, Spotify calls succeeded, screen came up.

### Follow-ups / things to watch

- If the Pi drops off Wi-Fi again, check the router's Wireless Log first: if several devices are
  flapping, restart the router; if only the Pi is, run `pi_network_check.sh`.
- An unknown 2.4 GHz device (`CC:8C:BF:27:FA:4E`) was failing the WPA handshake every ~20 s all
  night — probably a gadget with an old Wi-Fi password. Find it (vendor lookup of `CC:8C:BF`) and
  update or block it.
- `/etc/NetworkManager/conf.d/99-softbeard-wifi.conf` also enables DHCP/Wi-Fi debug logging; the
  logging lines can be removed once things stay stable (keep the power-save setting).
- The app currently exits on a network/auth error at startup, leaving a blank screen. Showing an
  error page instead would make this much easier to spot next time.

---

## Handy commands

| Task | Command |
|---|---|
| SSH when `.local` name fails | `ssh -o HostKeyAlias=softbeardipod kennethsebastian@192.168.50.148` |
| Wi-Fi link + signal | `iw dev wlan0 link` (or `/usr/sbin/iw`) |
| Power save state | `iw dev wlan0 get power_save` |
| Disconnects this boot | `journalctl -b \| grep -c CTRL-EVENT-DISCONNECTED` |
| Undervoltage history | `vcgencmd get_throttled` (`0x0` = none) |
| Witty Pi RTC time | `cd ~/wittypi && sudo bash -c '. ./utilities.sh; get_rtc_time'` |
| Running app processes | `ps -eo pid,etime,args \| grep -E "click\|softbeardIpod_app"` |
