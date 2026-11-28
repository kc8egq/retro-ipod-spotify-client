#!/bin/bash
# Live network / Wi-Fi / user check. Run ON THE PI (SSH or keyboard):
#   bash pi_network_check.sh            # Wi-Fi passwords hidden
#   bash pi_network_check.sh --show-psk # also show saved Wi-Fi passwords (uses sudo)
# Read-only: changes nothing.

SHOW_PSK=0; [ "$1" = "--show-psk" ] && SHOW_PSK=1
h() { printf '\n=== %s %s\n' "$1" "$(printf '=%.0s' $(seq 1 $((60 - ${#1}))))"; }

h "Identity"
echo "hostname : $(hostname)   user: $(whoami)   date: $(date)"
echo "uptime   : $(uptime -p)"
timedatectl 2>/dev/null | grep -E "Local time|synchronized|NTP service"

h "Wi-Fi link"
nmcli -t -f DEVICE,TYPE,STATE,CONNECTION device 2>/dev/null
IW=$(command -v iw || echo /usr/sbin/iw)
$IW dev wlan0 link 2>/dev/null || echo "iw not available or wlan0 missing"
echo "power save: $($IW dev wlan0 get power_save 2>/dev/null)"
rfkill list 2>/dev/null

h "IP / router / DNS"
ip -4 addr show wlan0 2>/dev/null | grep inet || echo "wlan0 has NO IPv4 address"
ip route | grep default || echo "NO default route"
grep nameserver /etc/resolv.conf 2>/dev/null
GW=$(ip route | awk '/default/{print $3; exit}')
[ -n "$GW" ] && ping -c 3 -W 2 "$GW" | tail -2

h "Saved Wi-Fi profiles"
nmcli -f NAME,TYPE,AUTOCONNECT,AUTOCONNECT-PRIORITY connection show 2>/dev/null
for c in $(nmcli -t -f NAME,TYPE connection show 2>/dev/null | awk -F: '$2=="802-11-wireless"{print $1}'); do
  echo "--- $c"
  nmcli -f 802-11-wireless.ssid,802-11-wireless.band,802-11-wireless.powersave,802-11-wireless-security.key-mgmt,ipv4.method,ipv4.addresses connection show "$c" 2>/dev/null
  if [ $SHOW_PSK = 1 ]; then
    sudo nmcli -s -g 802-11-wireless-security.psk connection show "$c" | sed 's/^/psk: /'
  fi
done

h "Visible networks (signal %)"
nmcli -f SSID,CHAN,SIGNAL,SECURITY device wifi list --rescan yes 2>/dev/null | head -15

h "Recent Wi-Fi / DHCP problems (this boot)"
journalctl -b --no-pager -o short 2>/dev/null | grep -E "CTRL-EVENT-DISCONNECTED|ip-config-unavailable|Activation: failed|brcmf_.*(fail|error)|inhibit bit" | tail -15
echo "disconnects this boot: $(journalctl -b --no-pager 2>/dev/null | grep -c CTRL-EVENT-DISCONNECTED)"

h "Power"
vcgencmd get_throttled 2>/dev/null  # 0x0 = no undervoltage ever this boot

h "Users"
awk -F: '$3==0 || ($3>=1000 && $3<60000) {printf "%-16s uid=%-5s home=%s shell=%s\n", $1, $3, $6, $7}' /etc/passwd
for u in $(awk -F: '$3>=1000 && $3<60000 {print $1}' /etc/passwd); do echo "$u groups: $(id -nG "$u")"; done

h "SSH server"
systemctl is-enabled ssh 2>/dev/null | sed 's/^/enabled: /'
systemctl is-active ssh 2>/dev/null | sed 's/^/active : /'
sudo sshd -T 2>/dev/null | grep -E "^(port|passwordauthentication|permitrootlogin|pubkeyauthentication) "
ss -tln 2>/dev/null | grep -E ":22\b" || echo "nothing listening on port 22"
echo
