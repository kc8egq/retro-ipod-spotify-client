#!/bin/bash
# Keep the Witty Pi 4 RTC correct.
#
# At boot the Witty Pi daemon copies its RTC into the system clock and turns NTP off.
# If the RTC drifts (or was set wrong) every boot comes up with the wrong date, which
# breaks HTTPS ("certificate is not yet valid") and with it Spotify.
#
# This runs once per boot (softbeard-rtc-sync.service): after the Witty Pi daemon has
# set the clock, it turns network time back on, waits for a sync, and writes the
# synced time into the RTC. With no network it just gives up quietly.
#
# Logs: journalctl -u softbeard-rtc-sync

WITTYPI_DIR=/home/kennethsebastian/wittypi
SYNC_WAIT_SECONDS=300

# Give the Witty Pi daemon time to finish its own rtc_to_system (which disables NTP).
sleep 30

timedatectl set-ntp true

for ((i = 0; i < SYNC_WAIT_SECONDS / 5; i++)); do
  if [ "$(timedatectl show -p NTPSynchronized --value)" = "yes" ]; then
    break
  fi
  sleep 5
done

if [ "$(timedatectl show -p NTPSynchronized --value)" != "yes" ]; then
  echo "No network time after ${SYNC_WAIT_SECONDS}s; RTC left unchanged."
  exit 0
fi

cd "$WITTYPI_DIR" || { echo "Witty Pi folder $WITTYPI_DIR not found"; exit 1; }
# shellcheck disable=SC1091
. ./utilities.sh >/dev/null 2>&1
before=$(get_rtc_time)
system_to_rtc >/dev/null
echo "Network time synced: $(date '+%F %T %Z'). RTC was: $before, now: $(get_rtc_time)"
fake-hwclock save 2>/dev/null || true
