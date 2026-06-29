import os
from dotenv import load_dotenv

load_dotenv()

SUBNET_PREFIX = "192.168.88"
INTERVAL_SECONDS = 30
SWEEP_TIMEOUT = 1
MAX_WORKERS = 64
LATENCY_THRESHOLD_MS = 80
DOWN_AFTER_FAILS = 3
PORT_SCAN_INTERVAL_SECONDS = 600
PUBLIC_MODE = True
KNOWN_DEVICES = {}

DB_PATH = "network_monitor.db"
NEON_URL = os.environ.get("NEON_URL", "")
