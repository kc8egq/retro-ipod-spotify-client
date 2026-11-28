#!/bin/bash
# Change the Pi's saved Wi-Fi network name/password from the Mac, using only the
# SD card's FAT boot partition (macOS can't write the Linux partition).
#
# How it works:
#   1. Asks for the SSID and password (password is typed hidden, asked twice).
#   2. Puts them in bootfs/wifi_new.txt, plus a one-shot script bootfs/wifi_update.sh.
#   3. Adds a one-shot option to cmdline.txt (backup kept as cmdline.txt.wifibak).
#   On the Pi's next boot the script restores cmdline.txt FIRST, rewrites the
#   NetworkManager profile (also turns Wi-Fi power saving off), shreds
#   wifi_new.txt, writes bootfs/wifi_update.log, and reboots into a normal boot.
#
# Usage (SD card in the Mac):   ./set_wifi_on_card.sh
#   BOOTFS=/some/folder ./set_wifi_on_card.sh   to target another folder (testing)
set -euo pipefail

B="${BOOTFS:-/Volumes/bootfs}"
[ -f "$B/cmdline.txt" ] || { echo "No cmdline.txt in $B - is the SD card inserted?"; exit 1; }
if grep -q "systemd.run=" "$B/cmdline.txt"; then
  echo "cmdline.txt already has a one-shot systemd.run option. Restore it first:"
  echo "  ls $B/cmdline.txt.*bak"
  exit 1
fi

read -r -p "Wi-Fi network name (SSID) [Softbeard]: " SSID
SSID="${SSID:-Softbeard}"
read -r -s -p "Wi-Fi password: " P1; echo
read -r -s -p "Same password again: " P2; echo
[ "$P1" = "$P2" ] || { echo "Passwords don't match. Nothing changed."; exit 1; }
LEN=${#P1}
if ! { [ "$LEN" -ge 8 ] && [ "$LEN" -le 63 ]; } && ! [[ "$P1" =~ ^[0-9a-fA-F]{64}$ ]]; then
  echo "WPA passwords are 8-63 characters (or a 64-digit hex key). Nothing changed."; exit 1
fi
case "$SSID$P1" in *$'\n'*) echo "Newlines aren't allowed. Nothing changed."; exit 1;; esac

# Secrets file: line 1 SSID, line 2 password. Read raw on the Pi, never passed through a shell.
printf '%s\n%s\n' "$SSID" "$P1" > "$B/wifi_new.txt"
unset P1 P2

cat > "$B/wifi_update.sh" <<'PI_SCRIPT'
#!/bin/bash
# One-shot, runs on the Pi via systemd.run. See set_wifi_on_card.sh on the Mac.
B=/boot/firmware
exec > "$B/wifi_update.log" 2>&1
date
# Restore the normal boot line before anything else.
if [ -f "$B/cmdline.txt.wifibak" ]; then
  cp "$B/cmdline.txt.wifibak" "$B/cmdline.txt" && rm -f "$B/cmdline.txt.wifibak" && sync
  echo "cmdline.txt restored"
fi
F=/etc/NetworkManager/system-connections/preconfigured.nmconnection
if [ -f "$B/wifi_new.txt" ]; then
  python3 - "$B/wifi_new.txt" "$F" <<'PY'
import configparser, os, shutil, sys, uuid
src, dst = sys.argv[1], sys.argv[2]
ssid, psk = open(src, encoding="utf-8").read().split("\n")[:2]
cp = configparser.ConfigParser(interpolation=None)
cp.optionxform = str
if os.path.exists(dst):
    cp.read(dst, encoding="utf-8")
    shutil.copy2(dst, "/root/preconfigured.nmconnection.bak")
    print("backed up old profile to /root/preconfigured.nmconnection.bak")
else:
    cp["connection"] = {"id": "preconfigured", "uuid": str(uuid.uuid4()), "type": "wifi"}
    cp["ipv4"] = {"method": "auto"}
    cp["ipv6"] = {"addr-gen-mode": "default", "method": "auto"}
    print("no existing profile - creating a new one")
for s in ("wifi", "wifi-security"):
    if not cp.has_section(s):
        cp.add_section(s)
cp["wifi"]["mode"] = "infrastructure"
cp["wifi"]["ssid"] = ssid
cp["wifi"]["powersave"] = "2"
cp["wifi-security"]["key-mgmt"] = "wpa-psk"
cp["wifi-security"]["psk"] = psk
with open(dst, "w", encoding="utf-8") as f:
    cp.write(f, space_around_delimiters=False)
os.chown(dst, 0, 0)
os.chmod(dst, 0o600)
print(f"profile updated: ssid={ssid!r}, password length {len(psk)}, powersave off")
PY
  shred -u "$B/wifi_new.txt" 2>/dev/null || rm -f "$B/wifi_new.txt"
  echo "secrets file removed"
else
  echo "no wifi_new.txt found - nothing to change"
fi
rm -f "$B/wifi_update.sh"
sync
echo "done, rebooting into normal boot"
exit 0
PI_SCRIPT

[ -f "$B/cmdline.txt.wifibak" ] || cp -X "$B/cmdline.txt" "$B/cmdline.txt.wifibak"
ORIG=$(tr -d '\n' < "$B/cmdline.txt.wifibak")
printf '%s systemd.run=/boot/firmware/wifi_update.sh systemd.run_success_action=reboot systemd.unit=kernel-command-line.target\n' "$ORIG" > "$B/cmdline.txt"
sync

echo
echo "Ready. On the Pi's next boot it will set SSID '$SSID', turn Wi-Fi power saving off,"
echo "then reboot normally (the screen stays blank for ~1 minute during the first boot)."
echo "Afterwards, bootfs/wifi_update.log says what happened."
if [ -z "${BOOTFS:-}" ]; then
  read -r -p "Eject the SD card now? [Y/n] " E
  [ "${E:-Y}" = "n" ] || diskutil eject "$B"
fi
