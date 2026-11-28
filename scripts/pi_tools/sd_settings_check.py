#!/usr/bin/env python3
"""Read the Pi's network, user and SSH settings straight off its SD card (read-only).

Run on the Mac with the Pi's SD card inserted:
    sudo ./venv/bin/python -I sd_settings_check.py            # auto-finds the Linux partition
    sudo ./venv/bin/python -I sd_settings_check.py /dev/rdisk5s2
    sudo ./venv/bin/python -I sd_settings_check.py --show-psk  # also print Wi-Fi passwords

Never writes to the card. Wi-Fi passwords are masked unless --show-psk is given.
Does not read password hashes (/etc/shadow), .env or token_cache.json.
"""
import configparser
import fcntl
import io
import re
import struct
import subprocess
import sys

import ext4


# ---------- raw device access (macOS needs sector-aligned reads and an ioctl for size) ----------
class AlignedDevice:
    CHUNK = 1024 * 1024

    def __init__(self, path):
        self.f = open(path, "rb", buffering=0)
        self.pos = 0
        self.cache = {}
        bs = struct.unpack("I", fcntl.ioctl(self.f.fileno(), 0x40046418, b"\0" * 4))[0]
        bc = struct.unpack("Q", fcntl.ioctl(self.f.fileno(), 0x40086419, b"\0" * 8))[0]
        self.size = bs * bc

    def _chunk(self, idx):
        c = self.cache.get(idx)
        if c is None:
            self.f.seek(idx * self.CHUNK)
            c = self.f.read(self.CHUNK)
            if len(self.cache) > 128:
                self.cache.clear()
            self.cache[idx] = c
        return c

    def peek(self, n):
        out, p = bytearray(), self.pos
        while n > 0 and p < self.size:
            idx, off = divmod(p, self.CHUNK)
            piece = self._chunk(idx)[off:off + n]
            if not piece:
                break
            out += piece
            p += len(piece)
            n -= len(piece)
        return bytes(out)

    def read(self, n=-1):
        data = self.peek(self.size - self.pos if n is None or n < 0 else n)
        self.pos += len(data)
        return data

    def seek(self, off, whence=io.SEEK_SET):
        self.pos = off if whence == io.SEEK_SET else (self.pos + off if whence == io.SEEK_CUR else self.size + off)
        return self.pos

    def tell(self):
        return self.pos


def find_linux_partition():
    out = subprocess.run(["diskutil", "list", "external"], capture_output=True, text=True).stdout
    m = re.findall(r"\bLinux\b.*?(disk\d+s\d+)\s*$", out, re.M)
    if not m:
        sys.exit("No external Linux partition found. Insert the SD card or pass the device, e.g. /dev/rdisk5s2")
    return "/dev/r" + m[0]


# ---------- filesystem helpers ----------
class Card:
    def __init__(self, dev):
        self.vol = ext4.Volume(AlignedDevice(dev), ignore_checksum=True)

    def inode(self, path):
        try:
            return self.vol.inode_at(path)
        except Exception:
            return None

    def read(self, path):
        ino = self.inode(path)
        if isinstance(ino, ext4.SymbolicLink):
            target = ino.readlink().decode()
            if not target.startswith("/"):
                target = path.rsplit("/", 1)[0] + "/" + target
            return self.read(target)
        if not isinstance(ino, ext4.File):
            return None
        return ino.open().read().decode("utf-8", errors="replace")

    def exists(self, path):
        return self.inode(path) is not None

    def ls(self, path):
        d = self.inode(path)
        if not isinstance(d, ext4.Directory):
            return []
        return sorted(e.name_str for e, _ in d.opendir() if e.name_str not in (".", ".."))


def mask(secret, show):
    if secret is None:
        return "(none)"
    if show:
        return secret
    return f"{secret[:1]}{'*' * max(len(secret) - 2, 0)}{secret[-1:]}  ({len(secret)} chars; --show-psk to reveal)"


def header(t):
    print(f"\n=== {t} " + "=" * max(60 - len(t), 3))


# ---------- sections ----------
def section_identity(c):
    header("Identity")
    print("hostname     :", (c.read("/etc/hostname") or "?").strip())
    hosts = [l for l in (c.read("/etc/hosts") or "").splitlines() if "127.0.1.1" in l]
    print("/etc/hosts   :", hosts[0] if hosts else "(no 127.0.1.1 line)")
    osr = c.read("/etc/os-release") or ""
    m = re.search(r'PRETTY_NAME="([^"]+)"', osr)
    print("OS           :", m.group(1) if m else "?")
    print("saved clock  :", (c.read("/etc/fake-hwclock.data") or "?").strip(), "(fake-hwclock, UTC)")


def section_wifi(c, show):
    header("Wi-Fi connection profiles (NetworkManager)")
    d = "/etc/NetworkManager/system-connections"
    names = c.ls(d)
    if not names:
        print("(none found)")
    for n in names:
        cp = configparser.ConfigParser(interpolation=None, strict=False)
        try:
            cp.read_string(c.read(f"{d}/{n}") or "")
        except configparser.Error as e:
            print(f"- {n}: could not parse ({e})")
            continue
        g = lambda s, k, dflt="(default)": cp.get(s, k, fallback=dflt)
        print(f"- file {n}")
        print(f"    id / type        : {g('connection', 'id')} / {g('connection', 'type')}")
        print(f"    autoconnect      : {g('connection', 'autoconnect', 'true (default)')}  priority={g('connection', 'autoconnect-priority', '0')}")
        if cp.has_section("wifi"):
            print(f"    SSID             : {g('wifi', 'ssid')}")
            print(f"    band / channel   : {g('wifi', 'band', 'any')} / {g('wifi', 'channel', 'any')}")
            print(f"    hidden           : {g('wifi', 'hidden', 'false')}")
            ps = g('wifi', 'powersave', '0')
            print(f"    powersave        : {ps}  (0=global default, 1=ignore, 2=OFF, 3=ON)")
            print(f"    MAC              : cloned={g('wifi', 'cloned-mac-address', 'permanent (default)')}")
        if cp.has_section("wifi-security"):
            print(f"    key-mgmt         : {g('wifi-security', 'key-mgmt')}  pmf={g('wifi-security', 'pmf', 'default')}")
            print(f"    password (psk)   : {mask(cp.get('wifi-security', 'psk', fallback=None), show)}")
        if cp.has_section("ipv4"):
            print(f"    IPv4             : method={g('ipv4', 'method')} address={g('ipv4', 'address1', '-')} dns={g('ipv4', 'dns', '-')}")

    header("NetworkManager global config")
    for p in ["/etc/NetworkManager/NetworkManager.conf"] + [
            f"/etc/NetworkManager/conf.d/{n}" for n in c.ls("/etc/NetworkManager/conf.d")]:
        txt = c.read(p)
        if txt is not None:
            body = [l for l in txt.splitlines() if l.strip() and not l.lstrip().startswith("#")]
            print(f"- {p}:")
            for l in body:
                print("    " + l)

    wpa = c.read("/etc/wpa_supplicant/wpa_supplicant.conf")
    if wpa:
        header("Legacy wpa_supplicant.conf")
        for l in wpa.splitlines():
            if l.strip().startswith("psk="):
                l = "    psk=" + mask(l.split("=", 1)[1].strip('"'), show)
            print(l)


def section_users(c):
    header("User accounts (no password hashes are read)")
    groups = {}
    for l in (c.read("/etc/group") or "").splitlines():
        parts = l.split(":")
        if len(parts) >= 4:
            for u in filter(None, parts[3].split(",")):
                groups.setdefault(u, []).append(parts[0])
    for l in (c.read("/etc/passwd") or "").splitlines():
        p = l.split(":")
        if len(p) < 7:
            continue
        uid = int(p[2])
        if uid == 0 or 1000 <= uid < 60000:
            interesting = [g for g in groups.get(p[0], []) if g in ("sudo", "gpio", "i2c", "spi", "bluetooth", "audio", "video", "netdev")]
            keys = c.read(f"{p[5]}/.ssh/authorized_keys")
            nkeys = len([k for k in (keys or "").splitlines() if k.strip() and not k.startswith("#")])
            print(f"- {p[0]:<16} uid={uid:<5} home={p[5]:<24} shell={p[6]}")
            print(f"    groups: {', '.join(interesting) or '-'}   ssh authorized_keys: {nkeys}")
    sudoers = c.ls("/etc/sudoers.d")
    print("sudoers.d    :", ", ".join(sudoers) or "-")


def section_ssh(c):
    header("SSH server")
    print("enabled at boot :", "yes" if c.exists("/etc/systemd/system/multi-user.target.wants/ssh.service")
          or c.exists("/etc/systemd/system/sshd.service") else "NO (ssh.service not enabled)")
    files = ["/etc/ssh/sshd_config"] + [f"/etc/ssh/sshd_config.d/{n}" for n in c.ls("/etc/ssh/sshd_config.d")]
    for p in files:
        txt = c.read(p) or ""
        opts = [l.strip() for l in txt.splitlines()
                if re.match(r"\s*(Port|ListenAddress|PasswordAuthentication|PermitRootLogin|PubkeyAuthentication|AllowUsers|KbdInteractiveAuthentication)\b", l)]
        print(f"- {p}: " + ("; ".join(opts) if opts else "(all defaults)"))


def section_radio(c):
    header("Radio / boot settings that affect Wi-Fi")
    print("rfkill default  :", (c.read("/etc/modprobe.d/rfkill_default.conf") or "-").strip())
    for n in c.ls("/var/lib/systemd/rfkill"):
        print(f"saved rfkill    : {n} = {(c.read('/var/lib/systemd/rfkill/' + n) or '').strip()}  (1 = blocked)")
    print("wifi country    :", ", ".join(re.findall(r"country=\w+", c.read("/etc/wpa_supplicant/wpa_supplicant.conf") or "")) or "(set via cmdline.txt regdom)")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    show = "--show-psk" in sys.argv
    dev = args[0] if args else find_linux_partition()
    print(f"Reading {dev} (read-only)")
    c = Card(dev)
    section_identity(c)
    section_wifi(c, show)
    section_users(c)
    section_ssh(c)
    section_radio(c)
    print()


if __name__ == "__main__":
    main()
