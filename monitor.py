"""
monitor.py  --  discovery-based network monitor.

Each cycle it:
  1. Ping-sweeps every address in your subnet in parallel.
  2. Reads the ARP table to map live IPs -> MAC addresses.
  3. Resolves reverse-DNS hostnames for live hosts.
  4. Looks up the device vendor from the MAC's OUI prefix (via nmap's database).
  5. Logs each device by MAC (stable) with current IP, latency, hostname, vendor.
  6. Every PORT_SCAN_INTERVAL_SECONDS, scans common home-network ports via nmap.

Tracking by MAC means a device that changes IP (DHCP) stays recognized.

Run:   python monitor.py     Stop:  Ctrl + C
"""

import os
import shutil
import socket
import sqlite3
import subprocess
import platform
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import config

# ---------------------------------------------------------------------------
# nmap integration (optional -- vendor lookup + port scanning)
# ---------------------------------------------------------------------------

_NMAP_BIN = shutil.which("nmap")
if _NMAP_BIN and not os.path.exists(_NMAP_BIN):
    _NMAP_BIN = None

_OUI_PATH = None
if _NMAP_BIN:
    candidate = os.path.normpath(
        os.path.join(os.path.dirname(_NMAP_BIN), "..", "share", "nmap", "nmap-mac-prefixes")
    )
    if os.path.exists(candidate):
        _OUI_PATH = candidate

HOME_PORTS = "22,23,53,80,443,445,554,3389,5000,7547,8080,8443,9100"


# ---------------------------------------------------------------------------
# Vendor (OUI) lookup
# ---------------------------------------------------------------------------

def load_oui_table():
    """Parse nmap's MAC prefix file -> {6-hex-prefix: vendor}. Returns {} if unavailable."""
    if not _OUI_PATH:
        return {}
    oui = {}
    try:
        with open(_OUI_PATH) as f:
            for line in f:
                if line.startswith("#") or not line.strip():
                    continue
                parts = line.split(None, 1)
                if len(parts) == 2:
                    oui[parts[0].upper()] = parts[1].strip()
    except OSError:
        pass
    return oui


def lookup_vendor(mac, oui_table):
    """Return vendor name for a MAC, or None."""
    if not mac or not oui_table:
        return None
    digits = "".join(p.zfill(2) for p in mac.split(":")).upper()
    return oui_table.get(digits[:6])


# ---------------------------------------------------------------------------
# Hostname resolution
# ---------------------------------------------------------------------------

def _gethostbyaddr(ip):
    try:
        name, _, _ = socket.gethostbyaddr(ip)
        return name
    except Exception:
        return None


def lookup_hostnames(ips):
    """Reverse-DNS all IPs in parallel. Returns {ip: hostname_or_None}."""
    if not ips:
        return {}
    with ThreadPoolExecutor(max_workers=min(32, len(ips))) as pool:
        future_to_ip = {pool.submit(_gethostbyaddr, ip): ip for ip in ips}
    results = {}
    for future, ip in future_to_ip.items():
        try:
            results[ip] = future.result()
        except Exception:
            results[ip] = None
    return results


# ---------------------------------------------------------------------------
# Port scanning
# ---------------------------------------------------------------------------

def scan_ports(ip):
    """Return [(port, service)] for open ports on ip. Returns [] if nmap unavailable."""
    if not _NMAP_BIN:
        return []
    try:
        result = subprocess.run(
            [_NMAP_BIN, "--unprivileged", "-p", HOME_PORTS, "--open",
             "-T4", "--host-timeout", "10s", ip],
            capture_output=True, text=True, timeout=15,
        )
        ports = []
        for line in result.stdout.splitlines():
            m = re.match(r"(\d+)/tcp\s+open\s+(\S+)", line)
            if m:
                ports.append((int(m.group(1)), m.group(2)))
        return ports
    except Exception:
        return []


def scan_all_ports(live_ips):
    """Scan common ports on all live IPs in parallel. Returns {ip: [(port, service)]}."""
    if not live_ips or not _NMAP_BIN:
        return {}
    with ThreadPoolExecutor(max_workers=min(8, len(live_ips))) as pool:
        future_to_ip = {pool.submit(scan_ports, ip): ip for ip in live_ips}
    results = {}
    for future, ip in future_to_ip.items():
        try:
            results[ip] = future.result()
        except Exception:
            results[ip] = []
    return results


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS pings (
            ts          TEXT,
            mac         TEXT,
            ip          TEXT,
            label       TEXT,
            is_up       INTEGER,
            latency_ms  REAL,
            hostname    TEXT,
            vendor      TEXT
        )
        """
    )
    # Migrate existing pings table if it was created before hostname/vendor were added
    for col in ("hostname TEXT", "vendor TEXT"):
        try:
            conn.execute(f"ALTER TABLE pings ADD COLUMN {col}")
        except Exception:
            pass

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS devices (
            mac         TEXT PRIMARY KEY,
            first_seen  TEXT,
            vendor      TEXT,
            hostname    TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ports (
            ts      TEXT,
            mac     TEXT,
            port    INTEGER,
            service TEXT
        )
        """
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Core networking
# ---------------------------------------------------------------------------

def ping(host, timeout_s):
    """Ping a host once. Returns (is_up, latency_ms). Cross-platform."""
    system = platform.system().lower()
    if system == "darwin":
        cmd = ["ping", "-c", "1", "-t", str(timeout_s), host]
    elif system == "windows":
        cmd = ["ping", "-n", "1", "-w", str(int(timeout_s * 1000)), host]
    else:
        cmd = ["ping", "-c", "1", "-W", str(timeout_s), host]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s + 2)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False, None
    if result.returncode != 0:
        return False, None
    match = re.search(r"time[=<]([\d.]+)", result.stdout)
    return True, (float(match.group(1)) if match else None)


def read_arp_table():
    """
    Read the system ARP cache -> {ip: mac}. Uses -n to skip DNS (avoids timeout on macOS).
    Skips broadcast/multicast/incomplete entries.
    """
    table = {}
    out = None
    for cmd in (["arp", "-an"], ["/usr/sbin/arp", "-an"]):
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if out.stdout:
                break
        except (subprocess.TimeoutExpired, FileNotFoundError):
            continue
    if not out or not out.stdout:
        return table
    for line in out.stdout.splitlines():
        # macOS prints octets without leading zeros, e.g. "d4:1:c3:e0:3c:60".
        m = re.search(r"\(([\d.]+)\) at ([0-9a-fA-F]{1,2}(?::[0-9a-fA-F]{1,2}){5})", line)
        if m:
            ip, mac = m.group(1), m.group(2).lower()
            if mac == "ff:ff:ff:ff:ff:ff" or mac.startswith(("1:0:5e", "01:00:5e")):
                continue
            table[ip] = mac
    return table


def discover(oui_table):
    """
    Find every live host on the subnet. Returns:
        {device_key: {"ip", "mac", "latency", "hostname", "vendor"}}
    """
    ips = [f"{config.SUBNET_PREFIX}.{i}" for i in range(1, 255)]

    def check(ip):
        up, lat = ping(ip, config.SWEEP_TIMEOUT)
        return ip, up, lat

    live = {}
    with ThreadPoolExecutor(max_workers=config.MAX_WORKERS) as pool:
        for ip, up, lat in pool.map(check, ips):
            if up:
                live[ip] = lat

    # Let ARP entries finalize; retry once if some live hosts are still missing.
    time.sleep(1.5)
    arp = read_arp_table()
    if any(ip not in arp for ip in live):
        time.sleep(1.5)
        arp.update(read_arp_table())

    hostnames = lookup_hostnames(list(live.keys()))

    hosts = {}
    for ip, lat in live.items():
        mac = arp.get(ip)
        key = mac if mac else ip
        hosts[key] = {
            "ip":       ip,
            "mac":      mac,
            "latency":  lat,
            "hostname": hostnames.get(ip),
            "vendor":   lookup_vendor(mac, oui_table),
        }
    return hosts


# ---------------------------------------------------------------------------
# Cycle recording
# ---------------------------------------------------------------------------

def record_cycle(conn, oui_table, do_port_scan=False):
    ts = datetime.now().isoformat(timespec="seconds")
    found = discover(oui_table)

    # Track devices: log first_seen, print alert for anything new
    for info in found.values():
        mac = info["mac"]
        if not mac:
            continue
        exists = conn.execute("SELECT 1 FROM devices WHERE mac=?", (mac,)).fetchone()
        if exists is None:
            conn.execute(
                "INSERT INTO devices (mac, first_seen, vendor, hostname) VALUES (?,?,?,?)",
                (mac, ts, info["vendor"], info["hostname"]),
            )
            label_parts = [p for p in [info.get("hostname"), info.get("vendor")] if p]
            print(f"  [NEW DEVICE] {mac}  {info['ip']}  {' / '.join(label_parts) or 'unknown'}")
        elif info.get("hostname"):
            conn.execute("UPDATE devices SET hostname=? WHERE mac=?", (info["hostname"], mac))

    # Optional port scan
    if do_port_scan and _NMAP_BIN:
        print("  [port scan] scanning live hosts...")
        port_results = scan_all_ports([i["ip"] for i in found.values() if i["ip"]])
        for info in found.values():
            ip = info["ip"]
            mac = info["mac"] or ip
            for port, service in port_results.get(ip, []):
                conn.execute(
                    "INSERT INTO ports (ts, mac, port, service) VALUES (?,?,?,?)",
                    (ts, mac, port, service),
                )
        total_open = sum(len(v) for v in port_results.values())
        print(f"  [port scan] done — {total_open} open port(s) across {len(port_results)} host(s)")

    # Log known devices (including DOWN rows when not seen this cycle)
    seen_macs = {info["mac"] for info in found.values() if info["mac"]}
    for mac, label in config.KNOWN_DEVICES.items():
        mac = mac.lower()
        if mac in seen_macs:
            info = next(i for i in found.values() if i["mac"] == mac)
            conn.execute(
                "INSERT INTO pings VALUES (?,?,?,?,?,?,?,?)",
                (ts, mac, info["ip"], label, 1, info["latency"],
                 info.get("hostname"), info.get("vendor")),
            )
        else:
            conn.execute(
                "INSERT INTO pings VALUES (?,?,?,?,?,?,?,?)",
                (ts, mac, None, label, 0, None, None, None),
            )

    # Log everything else alive but not in KNOWN_DEVICES
    known = {m.lower() for m in config.KNOWN_DEVICES}
    for key, info in found.items():
        if info["mac"] and info["mac"] in known:
            continue
        label = f"Unknown ({key})"
        conn.execute(
            "INSERT INTO pings VALUES (?,?,?,?,?,?,?,?)",
            (ts, key, info["ip"], label, 1, info["latency"],
             info.get("hostname"), info.get("vendor")),
        )

    conn.commit()

    macs_resolved = sum(1 for info in found.values() if info["mac"])
    print(f"  discovered {len(found)} live hosts ({macs_resolved} with MAC)")
    for key, info in sorted(found.items(), key=lambda x: x[1]["ip"]):
        lat = f"{info['latency']:.1f} ms" if info["latency"] is not None else "up"
        macshow = info["mac"] or "(no MAC)"
        detail = " / ".join(p for p in [info.get("hostname"), info.get("vendor")] if p)
        print(f"    {info['ip']:<16} {macshow:<20} {lat:<12} {detail}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    init_db()
    oui_table = load_oui_table()
    print(f"Discovery monitor on {config.SUBNET_PREFIX}.0/24, every {config.INTERVAL_SECONDS}s.")
    print(f"Logging to {config.DB_PATH}.")
    print(f"Vendor lookup: {'yes (' + str(len(oui_table)) + ' OUIs)' if oui_table else 'no'}  "
          f"nmap port scan: {'yes, every ' + str(config.PORT_SCAN_INTERVAL_SECONDS) + 's' if _NMAP_BIN else 'no'}.")
    print("Ctrl+C to stop.\n")

    conn = sqlite3.connect(config.DB_PATH)
    last_port_scan = 0
    try:
        while True:
            print(datetime.now().strftime("%H:%M:%S"))
            do_scan = (time.time() - last_port_scan) >= config.PORT_SCAN_INTERVAL_SECONDS
            record_cycle(conn, oui_table, do_port_scan=do_scan)
            if do_scan:
                last_port_scan = time.time()
            print()
            time.sleep(config.INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("\nStopped. Data saved in", config.DB_PATH)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
