#!/bin/bash
# Install the RTC sync boot task on the Pi. Run ON THE PI from this folder:
#   cd ~/retro-ipod-spotify-client/scripts/pi_tools/rtc_sync && sudo ./install.sh
# Remove:  sudo systemctl disable --now softbeard-rtc-sync && sudo rm /usr/local/sbin/softbeard-rtc-sync.sh /etc/systemd/system/softbeard-rtc-sync.service
set -e
cd "$(dirname "$0")"
install -m 755 softbeard-rtc-sync.sh /usr/local/sbin/softbeard-rtc-sync.sh
install -m 644 softbeard-rtc-sync.service /etc/systemd/system/softbeard-rtc-sync.service
systemctl daemon-reload
systemctl enable softbeard-rtc-sync.service
echo "Installed. Runs at every boot; check with: journalctl -u softbeard-rtc-sync"
