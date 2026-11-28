#!/bin/bash
# Turn Wi-Fi power saving OFF on the Pi and switch on detailed DHCP / Wi-Fi logging,
# using only the SD card's FAT boot partition. No password needed.
#
# On the Pi's next boot a one-shot script (via systemd.run) restores cmdline.txt FIRST,
#   - sets powersave=2 (off) in the 'preconfigured' NetworkManager profile,
#   - adds /etc/NetworkManager/conf.d/99-softbeard-wifi.conf (power save off for wlan0,
#     DHCP4/WIFI debug logging),
#   - writes bootfs/wifi_fix.log and reboots into a normal boot.
# Undo later on the Pi:  sudo rm /etc/NetworkManager/conf.d/99-softbeard-wifi.conf
#
# Usage (SD card in the Mac):   ./wifi_fix_on_card.sh
#   BOOTFS=/some/folder ./wifi_fix_on_card.sh   to target another folder (testing)
set -euo pipefail

B="${BOOTFS:-/Volumes/bootfs}"
[ -f "$B/cmdline.txt" ] || { echo "No cmdline.txt in $B - is the SD card inserted?"; exit 1; }
if grep -q "systemd.run=" "$B/cmdline.txt"; then
  echo "cmdline.txt already has a one-shot systemd.run option. Restore it first:"
  echo "  ls $B/cmdline.txt.*bak"
  exit 1
fi

cat > "$B/wifi_fix.sh" <<'PI_SCRIPT'
#!/bin/bash
# One-shot, runs on the Pi via systemd.run. See wifi_fix_on_card.sh on the Mac.
B=/boot/firmware
exec > "$B/wifi_fix.log" 2>&1
date
if [ -f "$B/cmdline.txt.fixbak" ]; then
  cp "$B/cmdline.txt.fixbak" "$B/cmdline.txt" && rm -f "$B/cmdline.txt.fixbak" && sync
  echo "cmdline.txt restored"
fi

mkdir -p /etc/NetworkManager/conf.d
cat > /etc/NetworkManager/conf.d/99-softbeard-wifi.conf <<'CONF'
# Added by wifi_fix_on_card.sh (softbeardIpod Wi-Fi debugging)
[connection-wlan0-powersave]
match-device=interface-name:wlan0
wifi.powersave=2

[logging]
level=INFO
domains=ALL:INFO,DHCP4:DEBUG,WIFI:DEBUG,DEVICE:DEBUG
CONF
echo "wrote /etc/NetworkManager/conf.d/99-softbeard-wifi.conf"

F=/etc/NetworkManager/system-connections/preconfigured.nmconnection
if [ -f "$F" ]; then
  cp -p "$F" /root/preconfigured.nmconnection.fixbak
  python3 - "$F" <<'PY'
import configparser, os, sys
dst = sys.argv[1]
cp = configparser.ConfigParser(interpolation=None)
cp.optionxform = str
cp.read(dst, encoding="utf-8")
if not cp.has_section("wifi"):
    cp.add_section("wifi")
cp["wifi"]["powersave"] = "2"
with open(dst, "w", encoding="utf-8") as f:
    cp.write(f, space_around_delimiters=False)
os.chown(dst, 0, 0)
os.chmod(dst, 0o600)
print("profile 'preconfigured': powersave=2 (off)")
PY
else
  echo "no preconfigured profile found; conf.d setting still applies"
fi

# Small snapshot of things that can fight over wlan0.
echo "--- enabled network-related units"
systemctl list-unit-files --state=enabled --no-pager 2>/dev/null | grep -Ei "dhcpcd|wpa_supplicant|networkd|NetworkManager|ifup|wittypi|uwi" || true
echo "--- NM conf.d"
ls -la /etc/NetworkManager/conf.d
rm -f "$B/wifi_fix.sh"
sync
echo "done, rebooting into normal boot"
exit 0
PI_SCRIPT

[ -f "$B/cmdline.txt.fixbak" ] || cp -X "$B/cmdline.txt" "$B/cmdline.txt.fixbak"
ORIG=$(tr -d '\n' < "$B/cmdline.txt.fixbak")
printf '%s systemd.run=/boot/firmware/wifi_fix.sh systemd.run_success_action=reboot systemd.unit=kernel-command-line.target\n' "$ORIG" > "$B/cmdline.txt"
sync

echo
echo "Ready. On the Pi's next boot it turns Wi-Fi power saving off and enables DHCP debug"
echo "logging, then reboots normally (screen blank for ~1 minute during the first boot)."
echo "Afterwards, bootfs/wifi_fix.log says what happened."
if [ -z "${BOOTFS:-}" ]; then
  read -r -p "Eject the SD card now? [Y/n] " E
  [ "${E:-Y}" = "n" ] || diskutil eject "$B"
fi
