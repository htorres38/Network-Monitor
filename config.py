"""
Central settings for the network monitor.
Edited by you; read by monitor.py and the dashboard.
"""

# Your network's first three octets. 
SUBNET_PREFIX = "192.168.88"

# How often a full discovery + ping cycle runs, in seconds.
INTERVAL_SECONDS = 30

# Ping timeout per host during the sweep (seconds). Short = faster sweep.
SWEEP_TIMEOUT = 1

# How many hosts to ping at once.
MAX_WORKERS = 64

# Latency over this (ms) flags a host "slow".
LATENCY_THRESHOLD_MS = 80

# A known device missing this many cycles in a row is alerted "down".
DOWN_AFTER_FAILS = 3

# How often to run the nmap port scan on live hosts (seconds). 600 = every 10 min.
PORT_SCAN_INTERVAL_SECONDS = 600

# Set to True when sharing the dashboard publicly.
# Masks MACs (vendor half visible), IPs (last octet hidden), hostnames (hidden),
# and replaces custom labels with generic device types.
PUBLIC_MODE = True

# Devices you care about, keyed by MAC address (MACs don't change; IPs do).
# Leave empty on the FIRST run -- the monitor will discover everything and
# print each device's MAC. Then copy the MACs of the devices you want to
# track for uptime into here with labels.
# Devices not listed here still get logged, just labeled "Unknown".
# Example:
#   KNOWN_DEVICES = {
#       "MAC": "Router / gateway",
#       "MAC": "Mac Laptop",
#   }
KNOWN_DEVICES = {}

DB_PATH = "network_monitor.db"
