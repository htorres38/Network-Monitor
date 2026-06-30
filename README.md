# Network Monitor Dashboard

A home network monitoring system that continuously discovers devices, tracks availability and latency, and surfaces alerts on a live dashboard.

**[View Dashboard →](https://network-monitor-dashboard.streamlit.app)**

---

## What it does

- Ping-sweeps your subnet every 30 seconds to find live hosts
- Reads the ARP table to map IPs to MAC addresses (stable device identity across IP changes)
- Resolves reverse-DNS hostnames for live hosts
- Looks up device vendors from MAC OUI prefixes via nmap
- Runs port scans on live hosts every 10 minutes and flags risky open ports
- Logs everything to a Neon (PostgreSQL) cloud database
- Displays a live Streamlit dashboard with:
  - Online / Offline / Network Health / Avg Latency / New Devices cards
  - Down and high-latency alerts
  - Status donut chart
  - 24-hour availability heatmap (15-minute buckets)
  - Latency over time line chart with 1H / 6H / 24H / ALL range selector
  - Connected devices table with hostname, IP, MAC, latency bar + trend arrow, uptime %, first seen
  - Open ports table.
  - Auto-refresh on a configurable cycle

---

## Requirements

- Python 3
- nmap (for vendor lookup and port scanning — optional but recommended)

```bash
brew install nmap        # macOS
```

```bash
pip install -r requirements.txt
```

---

## Setup

Edit `config.py` before running:

```python
SUBNET_PREFIX = "xxxx.xxxxx.xxxx"   # first three octets of your subnet
INTERVAL_SECONDS = 30         # how often to ping
LATENCY_THRESHOLD_MS = 80     # ms above which a host is flagged slow
```

Optionally add known devices so they get friendly labels and are tracked even when offline:

```python
KNOWN_DEVICES = {
    "MAC Address": "Router",
    "MAC Address": "Mac mini",
}
```

---

## Running

```bash
# Terminal 1 — start the collector (keep running)
python monitor.py
# or
caffeinate -i python3 monitor.py
## Keeps the Mac awake so the monitor doesn't pause when the screen goes to sleep. (Recommended)

# Terminal 2 — start the dashboard
streamlit run dashboard.py
```

---

## Public sharing

Set `PUBLIC_MODE = True` in `config.py` (default). This masks:
- MAC addresses — vendor prefix visible, device half hidden (`aa:bb:cc:xx:xx:xx`)
- IP addresses — last octet hidden (`192.168.1.xxx`)
- Hostnames — hidden
- Device labels — replaced with generic types (Apple device, Router, etc.)

The dashboard is deployed publicly via Streamlit Community Cloud. The Neon connection string is stored as a Streamlit secret and is never part of the repo.

---

## Files

| File | Purpose |
|------|---------|
| `monitor.py` | Collector — discovers devices, pings, scans ports, writes to Neon |
| `dashboard.py` | Streamlit dashboard |
| `data_utils.py` | DB queries, masking, per-device summary |
| `config.py` | All settings |
| `requirements.txt` | Python dependencies |
| `.env` | Local environment variables (gitignored — contains Neon connection string) |
