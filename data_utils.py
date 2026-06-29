import re
import psycopg2
import pandas as pd

import config

_VENDOR_TYPES = [
    (["routerboard", "mikrotik"],                                "Router"),
    (["cisco", "ubiquiti", "netgear", "linksys", "tp-link",
      "d-link", "zyxel", "arris"],                              "Router / AP"),
    (["roku"],                                                   "Streaming device"),
    (["amazon", "ring"],                                         "Amazon device"),
    (["google", "nest"],                                         "Google device"),
    (["apple"],                                                  "Apple device"),
    (["samsung"],                                                "Samsung device"),
    (["sony interactive", "playstation"],                        "Gaming console"),
    (["nintendo"],                                               "Gaming console"),
    (["microsoft", "xbox"],                                      "Microsoft device"),
    (["sony"],                                                   "Sony device"),
    (["lg electronics", "lg innotek"],                           "LG device"),
    (["raspberry pi"],                                           "Raspberry Pi"),
    (["espressif", "tuya", "sonoff", "shelly"],                  "Smart home device"),
    (["philips", "signify"],                                     "Smart home device"),
    (["synology", "western digital", "seagate", "qnap"],         "NAS / Storage"),
    (["brother", "epson", "lexmark", "canon", "ricoh"],          "Printer"),
    (["intel", "dell", "hewlett", "lenovo", "acer"],             "Computer"),
]


def vendor_to_type(vendor):
    if not isinstance(vendor, str) or not vendor:
        return "Device"
    v = vendor.lower()
    for keywords, label in _VENDOR_TYPES:
        if any(k in v for k in keywords):
            return label
    return "Device"


def mask_mac(mac):
    if not mac or ":" not in mac:
        return mac
    parts = mac.split(":")
    return ":".join(parts[:3]) + ":xx:xx:xx"


def mask_ip(ip):
    if not ip or ip == "-":
        return ip
    parts = ip.split(".")
    return ".".join(parts[:3]) + ".xxx" if len(parts) == 4 else ip


def apply_public_masks(df):
    df = df.copy()
    if "mac" in df.columns:
        def _mask_mac_field(val):
            v = str(val) if val and str(val) not in ("", "nan") else ""
            if not v:
                return val
            return mask_mac(v) if ":" in v else mask_ip(v)
        df["mac"] = df["mac"].apply(_mask_mac_field)
    if "ip_now" in df.columns:
        df["ip_now"] = df["ip_now"].apply(mask_ip)
    if "label" in df.columns:
        df["label"] = df.apply(lambda r: vendor_to_type(r.get("vendor")), axis=1)
    if "hostname" in df.columns:
        df["hostname"] = ""
    if "vendor" in df.columns:
        df["vendor"] = df["vendor"].apply(vendor_to_type)
    return df


def _get_neon_url():
    try:
        import streamlit as st
        return st.secrets["NEON_URL"]
    except Exception:
        return config.NEON_URL


def _connect():
    return psycopg2.connect(_get_neon_url())


_PINGS_COLS = ["ts", "mac", "ip", "label", "is_up", "latency_ms", "hostname", "vendor"]


def load_data():
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS pings (
            ts TEXT, mac TEXT, ip TEXT, label TEXT,
            is_up INTEGER, latency_ms REAL, hostname TEXT, vendor TEXT)""")
        conn.commit()
        cur.execute("SELECT ts, mac, ip, label, is_up, latency_ms, hostname, vendor FROM pings ORDER BY ts")
        df = pd.DataFrame(cur.fetchall(), columns=_PINGS_COLS)
    finally:
        conn.close()
    if not df.empty:
        df["ts"] = pd.to_datetime(df["ts"])
    return df


def load_data_recent(hours=24):
    from datetime import datetime, timedelta
    cutoff = (datetime.now() - timedelta(hours=hours)).isoformat(timespec="seconds")
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS pings (
            ts TEXT, mac TEXT, ip TEXT, label TEXT,
            is_up INTEGER, latency_ms REAL, hostname TEXT, vendor TEXT)""")
        conn.commit()
        cur.execute(
            "SELECT ts, mac, ip, label, is_up, latency_ms, hostname, vendor FROM pings WHERE ts >= %s ORDER BY ts",
            (cutoff,),
        )
        df = pd.DataFrame(cur.fetchall(), columns=_PINGS_COLS)
    finally:
        conn.close()
    if not df.empty:
        df["ts"] = pd.to_datetime(df["ts"])
    return df


def load_devices():
    conn = _connect()
    try:
        cur = conn.cursor()
        try:
            cur.execute("SELECT mac, first_seen, vendor, hostname FROM devices ORDER BY first_seen DESC")
            df = pd.DataFrame(cur.fetchall(), columns=["mac", "first_seen", "vendor", "hostname"])
        except Exception:
            df = pd.DataFrame(columns=["mac", "first_seen", "vendor", "hostname"])
    finally:
        conn.close()
    if not df.empty and "first_seen" in df.columns:
        df["first_seen"] = pd.to_datetime(df["first_seen"])
    return df


def load_recent_ports():
    conn = _connect()
    try:
        cur = conn.cursor()
        try:
            cur.execute("SELECT MAX(ts) AS ts FROM ports")
            latest_ts = cur.fetchone()[0]
            if latest_ts is None:
                return pd.DataFrame(), None
            cur.execute("SELECT ts, mac, port, service FROM ports WHERE ts=%s", (latest_ts,))
            df = pd.DataFrame(cur.fetchall(), columns=["ts", "mac", "port", "service"])
        except Exception:
            df = pd.DataFrame()
            latest_ts = None
    finally:
        conn.close()
    return df, latest_ts


def per_host_summary(df):
    rows = []
    for mac, group in df.groupby("mac"):
        latest   = group.iloc[-1]
        up_pings = group[group["is_up"] == 1]

        first_seen = group["ts"].min()
        last_seen  = up_pings["ts"].max() if not up_pings.empty else None

        state_vals  = group["is_up"].tolist()
        state_since = group.iloc[0]["ts"]
        for i in range(len(state_vals) - 2, -1, -1):
            if state_vals[i] != state_vals[-1]:
                state_since = group.iloc[i + 1]["ts"]
                break

        lat_trend = "→"
        clean_lat = up_pings["latency_ms"].dropna()
        if len(clean_lat) >= 6:
            recent = clean_lat.tail(3).mean()
            prev   = clean_lat.iloc[-6:-3].mean()
            if pd.notna(recent) and pd.notna(prev) and prev > 0:
                ratio = recent / prev
                lat_trend = "↑" if ratio > 1.15 else "↓" if ratio < 0.85 else "→"

        rows.append({
            "label":       latest["label"],
            "mac":         mac,
            "hostname":    latest.get("hostname") if "hostname" in latest.index else None,
            "vendor":      latest.get("vendor")   if "vendor"   in latest.index else None,
            "ip_now":      latest["ip"] if latest["is_up"] else "-",
            "is_up_now":   bool(latest["is_up"]),
            "latency_now": latest["latency_ms"] if latest["is_up"] else None,
            "uptime_pct":  round(group["is_up"].mean() * 100, 1),
            "first_seen":  first_seen,
            "last_seen":   last_seen,
            "state_since": state_since,
            "lat_trend":   lat_trend,
        })
    return pd.DataFrame(rows)


def compute_alerts(df):
    alerts = []
    for mac, group in df.groupby("mac"):
        label = group.iloc[-1]["label"]
        recent = group.tail(config.DOWN_AFTER_FAILS)
        if len(recent) == config.DOWN_AFTER_FAILS and recent["is_up"].sum() == 0:
            alerts.append({"level": "down", "label": label, "mac": mac,
                           "msg": f"DOWN - {config.DOWN_AFTER_FAILS} missed cycles in a row"})
            continue
        latest = group.iloc[-1]
        if latest["is_up"] and pd.notna(latest["latency_ms"]) and latest["latency_ms"] > config.LATENCY_THRESHOLD_MS:
            alerts.append({"level": "slow", "label": label, "mac": mac,
                           "msg": f"HIGH LATENCY - {latest['latency_ms']:.0f} ms "
                                  f"(threshold {config.LATENCY_THRESHOLD_MS} ms)"})
    return alerts


_IP_RE  = re.compile(r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}")
_MAC_RE = re.compile(r"[0-9a-fA-F]{1,2}(?::[0-9a-fA-F]{1,2}){5}")


def _mask_label(label):
    label = _IP_RE.sub(lambda m: mask_ip(m.group()), str(label))
    label = _MAC_RE.sub(lambda m: mask_mac(m.group()), label)
    return label


def latency_over_time(df):
    if df.empty:
        return df
    if config.PUBLIC_MODE:
        df = df.copy()
        df["label"] = df["vendor"].apply(vendor_to_type)
    return df.pivot_table(index="ts", columns="label", values="latency_ms")
