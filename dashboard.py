import html as _html
from datetime import datetime, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import config
import data_utils

st.set_page_config(
    page_title="Network Monitor",
    page_icon="🛰",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""<style>
#MainMenu, footer, header, [data-testid="stToolbar"], .stDeployButton {
    visibility: hidden !important;
    height: 0 !important;
}
.stApp { background: #060a12; }
.block-container {
    padding: 1.5rem 2.5rem 3rem 2.5rem !important;
    max-width: 100% !important;
}

.cards-row {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 14px;
    margin-bottom: 22px;
}
.card {
    background: #0b1222;
    border: 1px solid #131e32;
    border-radius: 10px;
    padding: 20px 22px 16px;
    position: relative;
    overflow: hidden;
}
.card-top { position: absolute; top: 0; left: 0; right: 0; height: 2px; }
.card-lbl {
    font-size: 9px;
    letter-spacing: 2.5px;
    color: #2e3f5e;
    text-transform: uppercase;
    font-family: 'SF Mono','Cascadia Code','Fira Code',monospace;
    margin-bottom: 12px;
}
.card-val {
    font-size: 42px;
    font-weight: 800;
    line-height: 1;
    font-family: 'SF Mono','Cascadia Code','Fira Code',monospace;
    margin-bottom: 6px;
}
.card-sub {
    font-size: 10px;
    color: #2e3f5e;
    font-family: 'SF Mono','Cascadia Code','Fira Code',monospace;
}

.alerts-wrap { margin-bottom: 22px; }
.alert-row {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 9px 16px;
    border-radius: 6px;
    margin: 4px 0;
    font-size: 12px;
    font-family: 'SF Mono','Cascadia Code','Fira Code',monospace;
}
.a-down { background: rgba(255,51,102,.08); border-left: 3px solid #ff3366; color: #fca5a5; }
.a-slow { background: rgba(251,191,36,.08); border-left: 3px solid #fbbf24; color: #fde68a; }
.a-ok   { background: rgba(0,255,136,.06);  border-left: 3px solid #00ff88; color: #6ee7b7; }

.sec {
    font-size: 9px;
    letter-spacing: 3px;
    color: #2e3f5e;
    text-transform: uppercase;
    font-family: 'SF Mono','Cascadia Code','Fira Code',monospace;
    padding-bottom: 10px;
    margin-bottom: 14px;
    border-bottom: 1px solid #0f1929;
}

.dtbl {
    width: 100%;
    border-collapse: collapse;
    font-family: 'SF Mono','Cascadia Code','Fira Code',monospace;
    font-size: 12px;
}
.dtbl th {
    font-size: 9px;
    letter-spacing: 2px;
    color: #2e3f5e;
    text-transform: uppercase;
    padding: 8px 14px;
    text-align: left;
    border-bottom: 1px solid #0f1929;
    white-space: nowrap;
}
.dtbl td {
    padding: 12px 14px;
    border-bottom: 1px solid #090f1b;
    color: #5a6f8e;
    vertical-align: middle;
}
.dtbl tr:last-child td { border-bottom: none; }
.dtbl tr:hover td { background: rgba(255,255,255,.015); }
.dt-name { color: #b8c8e0 !important; }

.sdot {
    display: inline-block;
    width: 7px; height: 7px;
    border-radius: 50%;
    margin-right: 9px;
    vertical-align: middle;
}
.s-up   { background: #00ff88; box-shadow: 0 0 6px #00ff8866; }
.s-down { background: #ff3366; box-shadow: 0 0 6px #ff336666; }

.lw   { display: flex; align-items: center; gap: 8px; }
.lbar { flex: 1; height: 3px; background: #0f1929; border-radius: 2px; min-width: 50px; overflow: hidden; }
.lfil { height: 100%; border-radius: 2px; }

.ub   { display: inline-block; padding: 2px 8px; border-radius: 100px; font-size: 10px; font-weight: 700; }
.u-hi { background: rgba(0,255,136,.12); color: #00ff88; }
.u-md { background: rgba(251,191,36,.12); color: #fbbf24; }
.u-lo { background: rgba(255,51,102,.12); color: #ff3366; }

.ptbl {
    width: 100%;
    border-collapse: collapse;
    font-family: 'SF Mono','Cascadia Code','Fira Code',monospace;
    font-size: 12px;
}
.ptbl th {
    font-size: 9px;
    letter-spacing: 2px;
    color: #2e3f5e;
    text-transform: uppercase;
    padding: 8px 14px;
    text-align: left;
    border-bottom: 1px solid #0f1929;
}
.ptbl td {
    padding: 10px 14px;
    border-bottom: 1px solid #090f1b;
    color: #5a6f8e;
}
.ptbl tr:last-child td { border-bottom: none; }
.ptbl tr:hover td { background: rgba(255,255,255,.015); }
.p-port { color: #38bdf8 !important; }
.p-svc  { color: #a78bfa !important; }

div[data-testid="stButton"] > button {
    background: transparent !important;
    border: 1px solid #131e32 !important;
    color: #2e3f5e !important;
    font-family: 'SF Mono','Cascadia Code','Fira Code',monospace !important;
    font-size: 9px !important;
    letter-spacing: 2px !important;
    text-transform: uppercase !important;
    padding: 6px 16px !important;
    border-radius: 6px !important;
}
div[data-testid="stButton"] > button:hover {
    border-color: #00ff88 !important;
    color: #00ff88 !important;
}

::-webkit-scrollbar { width: 4px; height: 4px; }
::-webkit-scrollbar-track { background: #090f1b; }
::-webkit-scrollbar-thumb { background: #1a2a42; border-radius: 2px; }
</style>""", unsafe_allow_html=True)

df_all = data_utils.load_data()
df_24h = df_all

if df_all.empty:
    st.markdown("""
    <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;
                height:60vh;font-family:'SF Mono','Cascadia Code',monospace;color:#2e3f5e;">
        <div style="font-size:40px;margin-bottom:20px">📡</div>
        <div style="font-size:13px;letter-spacing:3px">NO DATA YET</div>
        <div style="font-size:11px;margin-top:10px;letter-spacing:1px">
            Start <code style="color:#38bdf8">python monitor.py</code> and give it a minute.
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

summary = data_utils.per_host_summary(df_all)
alerts  = data_utils.compute_alerts(df_all)
if config.PUBLIC_MODE:
    summary = data_utils.apply_public_masks(summary)

hosts_total = len(summary)
up_now      = int(summary["is_up_now"].sum())
down_now    = hosts_total - up_now
live_lat    = summary.loc[summary["is_up_now"], "latency_now"].dropna()
avg_lat     = round(live_lat.mean(), 1) if not live_lat.empty else 0
health_pct  = round(summary["uptime_pct"].mean(), 1) if not summary.empty else 0

devices_df  = data_utils.load_devices()
new_dev_list = []
new_count    = 0
if not devices_df.empty and "first_seen" in devices_df.columns:
    cutoff_hr    = datetime.now() - timedelta(hours=1)
    _new         = devices_df[devices_df["first_seen"] >= cutoff_hr]
    new_count    = len(_new)
    new_dev_list = list(_new.itertuples())


def _duration(ts):
    if ts is None:
        return ""
    try:
        secs = int((datetime.now() - ts.to_pydatetime()).total_seconds())
    except Exception:
        return ""
    if secs < 60:
        return f"{secs}s"
    if secs < 3600:
        return f"{secs // 60}m"
    h, m = divmod(secs // 60, 60)
    return f"{h}h {m}m" if m else f"{h}h"

def _time_ago(ts):
    if ts is None:
        return "—"
    try:
        secs = int((datetime.now() - ts.to_pydatetime()).total_seconds())
    except Exception:
        return "—"
    if secs < 3600:
        return f"{secs // 60}m ago"
    if secs < 86400:
        return f"{secs // 3600}h ago"
    if secs < 86400 * 7:
        return f"{secs // 86400}d ago"
    return ts.strftime("%b ") + str(ts.day)


h_l, h_m, h_r = st.columns([5, 2, 1])
with h_l:
    now_str = datetime.now().strftime("%Y-%m-%d · %H:%M:%S")
    st.markdown(f"""
    <div style="padding: 4px 0 20px 0;">
      <div style="font-size:19px;font-weight:800;color:#c8d5ea;
                  font-family:'SF Mono','Cascadia Code',monospace;letter-spacing:3px;">
        ◈ NETWORK MONITOR
      </div>
      <div style="font-size:10px;color:#2e3f5e;
                  font-family:'SF Mono','Cascadia Code',monospace;
                  letter-spacing:2px;margin-top:5px;">
        {"Local Network" if config.PUBLIC_MODE else _html.escape(config.SUBNET_PREFIX) + ".0/24"} &nbsp;·&nbsp; {now_str}
        &nbsp;·&nbsp; {config.INTERVAL_SECONDS}s CYCLE
      </div>
    </div>
    """, unsafe_allow_html=True)
with h_m:
    st.markdown("<div style='padding-top:16px'></div>", unsafe_allow_html=True)
    auto_refresh = st.checkbox("AUTO-REFRESH", value=False, key="ar")
with h_r:
    st.markdown("<div style='padding-top:12px'></div>", unsafe_allow_html=True)
    if st.button("⟳  REFRESH"):
        st.rerun()

if auto_refresh:
    st.markdown(
        f'<meta http-equiv="refresh" content="{config.INTERVAL_SECONDS}">',
        unsafe_allow_html=True,
    )

h_color = "#00ff88" if health_pct >= 90 else "#fbbf24" if health_pct >= 70 else "#ff3366"
l_color = "#00ff88" if avg_lat < 30    else "#fbbf24" if avg_lat < config.LATENCY_THRESHOLD_MS else "#ff3366"
n_color = "#fbbf24" if new_count > 0   else "#2e3f5e"

st.markdown(f"""
<div class="cards-row">
  <div class="card">
    <div class="card-top" style="background:#00ff88"></div>
    <div class="card-lbl">Online</div>
    <div class="card-val" style="color:#00ff88">{up_now}</div>
    <div class="card-sub">of {hosts_total} total devices</div>
  </div>
  <div class="card">
    <div class="card-top" style="background:#ff3366"></div>
    <div class="card-lbl">Offline</div>
    <div class="card-val" style="color:#ff3366">{down_now}</div>
    <div class="card-sub">devices unreachable</div>
  </div>
  <div class="card">
    <div class="card-top" style="background:{h_color}"></div>
    <div class="card-lbl">Network Health</div>
    <div class="card-val" style="color:{h_color}">{health_pct}%</div>
    <div class="card-sub">avg uptime · all devices</div>
  </div>
  <div class="card">
    <div class="card-top" style="background:{l_color}"></div>
    <div class="card-lbl">Avg Latency</div>
    <div class="card-val" style="color:{l_color}">{avg_lat}</div>
    <div class="card-sub">ms · threshold {config.LATENCY_THRESHOLD_MS} ms</div>
  </div>
  <div class="card">
    <div class="card-top" style="background:{n_color}"></div>
    <div class="card-lbl">New Devices</div>
    <div class="card-val" style="color:{n_color}">{new_count}</div>
    <div class="card-sub">joined in last hour</div>
  </div>
</div>
""", unsafe_allow_html=True)

alert_rows = ""
for nd in new_dev_list:
    if config.PUBLIC_MODE:
        alert_rows += (
            f'<div class="alert-row a-slow">⚑ &nbsp;'
            f'NEW DEVICE DETECTED — first seen {nd.first_seen.strftime("%H:%M")}</div>'
        )
    else:
        lbl = " / ".join(
            p for p in [getattr(nd, "hostname", None), getattr(nd, "vendor", None)]
            if p and str(p) != "nan"
        )
        alert_rows += (
            f'<div class="alert-row a-slow">⚑ &nbsp; NEW DEVICE &nbsp;'
            f'<b>{_html.escape(str(nd.mac))}</b>'
            f'{" · " + _html.escape(lbl) if lbl else ""}'
            f' &nbsp; first seen {nd.first_seen.strftime("%H:%M")}</div>'
        )

for a in alerts:
    raw_mac = a["mac"]
    if config.PUBLIC_MODE:
        mac_str = data_utils.mask_mac(raw_mac) if ":" in raw_mac else data_utils.mask_ip(raw_mac)
    else:
        mac_str = raw_mac
    lbl_str = data_utils.vendor_to_type(None) if config.PUBLIC_MODE else a["label"]
    cls  = "a-down" if a["level"] == "down" else "a-slow"
    icon = "✕" if a["level"] == "down" else "⚠"
    alert_rows += (
        f'<div class="alert-row {cls}">'
        f'{icon} &nbsp; <b>{_html.escape(lbl_str)}</b>'
        f' &nbsp; <span style="color:#2e3f5e">{_html.escape(mac_str)}</span>'
        f' &nbsp; {_html.escape(a["msg"])}</div>'
    )

if not alert_rows:
    alert_rows = '<div class="alert-row a-ok">✓ &nbsp; All systems nominal — no active alerts</div>'

st.markdown(f'<div class="alerts-wrap">{alert_rows}</div>', unsafe_allow_html=True)

_DONUT_BASE = dict(
    paper_bgcolor="#0b1222",
    plot_bgcolor="#0b1222",
    font=dict(family="'SF Mono','Cascadia Code',monospace", color="#2e3f5e", size=10),
    margin=dict(l=10, r=10, t=10, b=10),
    height=210,
    showlegend=True,
    legend=dict(
        bgcolor="rgba(0,0,0,0)",
        font=dict(color="#5a6f8e", size=10),
        orientation="v",
        x=0.58, y=0.5, xanchor="left", yanchor="middle",
    ),
    hoverlabel=dict(
        bgcolor="#0b1222",
        bordercolor="#131e32",
        font=dict(color="#c8d5ea", size=11, family="monospace"),
    ),
)

d1, d2 = st.columns([3, 7])

with d1:
    st.markdown('<div class="sec">NETWORK STATUS</div>', unsafe_allow_html=True)
    fig_st = go.Figure(go.Pie(
        labels=["Online", "Offline"],
        values=[max(up_now, 0), max(down_now, 0)],
        hole=0.68,
        marker=dict(
            colors=["#00ff88", "#ff3366"],
            line=dict(color="#060a12", width=3),
        ),
        textinfo="none",
        hovertemplate="%{label}: %{value}<extra></extra>",
        sort=False,
    ))
    fig_st.add_annotation(
        text=f"<b>{up_now}</b><br><span style='font-size:10px;color:#2e3f5e'>ONLINE</span>",
        x=0.27, y=0.5, showarrow=False,
        font=dict(color="#c8d5ea", size=18),
        xref="paper", yref="paper", align="center",
    )
    fig_st.update_layout(**_DONUT_BASE)
    st.plotly_chart(fig_st, use_container_width=True, config={"displayModeBar": False})

with d2:
    st.markdown('<div class="sec">AVAILABILITY · ALL TIME</div>', unsafe_allow_html=True)

    if not df_24h.empty:
        df_heat = df_24h.copy()
        if config.PUBLIC_MODE:
            df_heat["label"] = df_heat["vendor"].apply(data_utils.vendor_to_type)

        df_heat["bucket"] = df_heat["ts"].dt.floor("15min")

        agg_h = df_heat.groupby(["label", "bucket"], sort=True).agg(
            is_up_sum=("is_up", "sum"),
            avg_lat=("latency_ms", "mean"),
        ).reset_index()

        agg_h["status"] = 0
        mask_up = agg_h["is_up_sum"] > 0
        agg_h.loc[mask_up & (agg_h["avg_lat"].isna() | (agg_h["avg_lat"] < 30)), "status"] = 1
        agg_h.loc[mask_up & (agg_h["avg_lat"] >= 30) & (agg_h["avg_lat"] < config.LATENCY_THRESHOLD_MS), "status"] = 2
        agg_h.loc[mask_up & (agg_h["avg_lat"] >= config.LATENCY_THRESHOLD_MS), "status"] = 3
        pivot_h = (
            agg_h.pivot(index="label", columns="bucket", values="status")
            .fillna(-1)
        )

        _STATUS_LBL = {-1: "No data", 0: "Offline", 1: "Online · fast", 2: "Online · slow", 3: "Online · high latency"}
        z_text = [
            [_STATUS_LBL.get(int(v), "—") for v in row]
            for row in pivot_h.values.tolist()
        ]

        _HEAT_CS = [
            [0.00, "#0b1222"], [0.20, "#0b1222"],
            [0.20, "#1e3050"], [0.40, "#1e3050"],
            [0.40, "#00ff88"], [0.60, "#00ff88"],
            [0.60, "#fbbf24"], [0.80, "#fbbf24"],
            [0.80, "#ff3366"], [1.00, "#ff3366"],
        ]

        heat_height = max(160, min(38 * len(pivot_h) + 60, 380))

        fig_h = go.Figure(go.Heatmap(
            z=pivot_h.values.tolist(),
            x=pivot_h.columns.tolist(),
            y=pivot_h.index.tolist(),
            text=z_text,
            hovertemplate="<b>%{y}</b><br>%{x|%H:%M}<br>%{text}<extra></extra>",
            colorscale=_HEAT_CS,
            zmin=-1, zmax=4,
            showscale=False,
            xgap=2,
            ygap=3,
        ))
        fig_h.update_layout(
            paper_bgcolor="#0b1222",
            plot_bgcolor="#0b1222",
            font=dict(family="'SF Mono','Cascadia Code',monospace", color="#2e3f5e", size=10),
            xaxis=dict(
                showgrid=False,
                tickformat="%H:%M",
                dtick=7200000,
                type="date",
                tickcolor="#2e3f5e",
                linecolor="#0f1929",
            ),
            yaxis=dict(
                showgrid=False,
                tickcolor="#2e3f5e",
                linecolor="#0f1929",
                autorange="reversed",
            ),
            margin=dict(l=10, r=10, t=10, b=10),
            height=heat_height,
            hoverlabel=dict(
                bgcolor="#0b1222",
                bordercolor="#131e32",
                font=dict(color="#c8d5ea", size=11, family="monospace"),
            ),
        )
        st.plotly_chart(fig_h, use_container_width=True, config={"displayModeBar": False})

        st.markdown("""
        <div style="display:flex;gap:18px;font-family:monospace;font-size:10px;
                    color:#2e3f5e;padding:2px 0 8px 4px;">
          <span><span style="display:inline-block;width:10px;height:10px;
                background:#1e3050;border-radius:2px;margin-right:5px;vertical-align:middle"></span>Offline</span>
          <span><span style="display:inline-block;width:10px;height:10px;
                background:#00ff88;border-radius:2px;margin-right:5px;vertical-align:middle"></span>Fast</span>
          <span><span style="display:inline-block;width:10px;height:10px;
                background:#fbbf24;border-radius:2px;margin-right:5px;vertical-align:middle"></span>Slow</span>
          <span><span style="display:inline-block;width:10px;height:10px;
                background:#ff3366;border-radius:2px;margin-right:5px;vertical-align:middle"></span>High latency</span>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(
            '<div style="font-family:monospace;font-size:11px;color:#2e3f5e;'
            'padding:60px 0;text-align:center;letter-spacing:2px;">NO DATA</div>',
            unsafe_allow_html=True,
        )

st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

col_l, col_r = st.columns([6, 4])

with col_l:
    st.markdown('<div class="sec">LATENCY OVER TIME &nbsp;·&nbsp; ALL TIME</div>', unsafe_allow_html=True)

    if not df_24h.empty:
        pivot = data_utils.latency_over_time(df_24h)
        max_ts = pivot.index.max()
        min_ts = pivot.index.min()

        PALETTE = [
            "#00ff88", "#38bdf8", "#f472b6", "#fbbf24",
            "#a78bfa", "#fb923c", "#34d399", "#818cf8",
            "#e879f9", "#facc15",
        ]
        fig = go.Figure()
        for i, device_col in enumerate(pivot.columns):
            fig.add_trace(go.Scatter(
                x=pivot.index,
                y=pivot[device_col],
                name=str(device_col),
                mode="lines",
                line=dict(
                    color=PALETTE[i % len(PALETTE)],
                    width=1.8,
                    shape="spline",
                    smoothing=0.5,
                ),
                connectgaps=False,
                hovertemplate="%{y:.1f} ms<extra>%{fullData.name}</extra>",
            ))

        fig.update_layout(
            paper_bgcolor="#0b1222",
            plot_bgcolor="#090f1b",
            font=dict(
                family="'SF Mono','Cascadia Code',monospace",
                color="#2e3f5e",
                size=10,
            ),
            xaxis=dict(
                gridcolor="#0f1929",
                showgrid=True,
                tickcolor="#2e3f5e",
                linecolor="#0f1929",
                type="date",
                range=[
                    (max_ts - pd.Timedelta(hours=24)).isoformat(),
                    max_ts.isoformat(),
                ],
            ),
            yaxis=dict(
                gridcolor="#0f1929",
                showgrid=True,
                tickcolor="#2e3f5e",
                linecolor="#0f1929",
                title=dict(text="ms", font=dict(color="#2e3f5e", size=10)),
                rangemode="tozero",
                zeroline=False,
            ),
            showlegend=False,
            margin=dict(l=40, r=10, t=30, b=10),
            height=350,
            updatemenus=[dict(
                type="buttons",
                direction="right",
                x=0, xanchor="left",
                y=1.06, yanchor="bottom",
                showactive=True,
                bgcolor="#0b1222",
                borderwidth=1,
                bordercolor="#131e32",
                font=dict(color="#5a6f8e", size=10, family="monospace"),
                buttons=[
                    dict(label="1H", method="relayout", args=[{"xaxis.range": [
                        (max_ts - pd.Timedelta(hours=1)).isoformat(), max_ts.isoformat()]}]),
                    dict(label="6H", method="relayout", args=[{"xaxis.range": [
                        (max_ts - pd.Timedelta(hours=6)).isoformat(), max_ts.isoformat()]}]),
                    dict(label="24H", method="relayout", args=[{"xaxis.range": [
                        (max_ts - pd.Timedelta(hours=24)).isoformat(), max_ts.isoformat()]}]),
                    dict(label="ALL", method="relayout", args=[{"xaxis.range": [
                        min_ts.isoformat(), max_ts.isoformat()]}]),
                ],
            )],
            hovermode="x unified",
            hoverlabel=dict(
                bgcolor="#0b1222",
                bordercolor="#131e32",
                font=dict(color="#c8d5ea", size=11, family="monospace"),
            ),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    else:
        st.markdown(
            '<div style="font-family:monospace;font-size:11px;color:#2e3f5e;'
            'padding:60px 0;text-align:center;letter-spacing:2px;">'
            'NO LATENCY DATA IN LAST 24H</div>',
            unsafe_allow_html=True,
        )

with col_r:
    st.markdown('<div class="sec">CONNECTED DEVICES</div>', unsafe_allow_html=True)

    lat_vals  = summary["latency_now"].dropna()
    max_lat_v = float(lat_vals.max()) if not lat_vals.empty else 100.0

    rows = ""
    for _, row in summary.sort_values(
        ["is_up_now", "uptime_pct"], ascending=[False, False]
    ).iterrows():
        is_up   = bool(row["is_up_now"])
        dot_cls = "s-up" if is_up else "s-down"

        label    = _html.escape(str(row.get("label", "—")))
        hostname = str(row.get("hostname") or "")
        hostname = "" if hostname in ("nan", "None", "") else _html.escape(hostname)
        name_cell = (
            f'<span class="sdot {dot_cls}"></span>{label}'
            + (f'<br><span style="font-size:10px;color:#2e3f5e;padding-left:16px">{hostname}</span>' if hostname else "")
        )

        dur = _duration(row.get("state_since"))
        state_lbl = (
            f'<span style="color:#00ff88">Up</span>'
            if is_up else
            f'<span style="color:#ff3366">Down</span>'
        )
        status_cell = f'{state_lbl} <span style="color:#2e3f5e">· {dur}</span>' if dur else state_lbl

        ip      = _html.escape(str(row.get("ip_now", "—")))
        mac_raw = str(row.get("mac", ""))
        mac     = "—" if ":" not in mac_raw or mac_raw in ("", "nan") else _html.escape(mac_raw)

        lat_v     = row.get("latency_now")
        lat_trend = str(row.get("lat_trend", "→"))
        if is_up and lat_v is not None and lat_v == lat_v:
            pct = min(100.0, lat_v / max_lat_v * 100)
            clr = (
                "#00ff88" if lat_v < 30
                else "#fbbf24" if lat_v < config.LATENCY_THRESHOLD_MS
                else "#ff3366"
            )
            trend_clr = "#ff3366" if lat_trend == "↑" else "#00ff88" if lat_trend == "↓" else "#2e3f5e"
            lat_cell = (
                f'<div class="lw">'
                f'<span style="color:{clr};min-width:44px;display:inline-block">{lat_v:.0f}&nbsp;ms</span>'
                f'<div class="lbar"><div class="lfil" style="width:{pct:.0f}%;background:{clr}"></div></div>'
                f'<span style="color:{trend_clr};font-size:11px">{lat_trend}</span>'
                f'</div>'
            )
        else:
            last_s = _time_ago(row.get("last_seen"))
            lat_cell = f'<span style="color:#2e3f5e;font-size:10px">last seen {last_s}</span>'

        ut     = row.get("uptime_pct", 0)
        ut     = 0 if ut != ut else ut
        ub_cls = "u-hi" if ut >= 90 else "u-md" if ut >= 70 else "u-lo"

        first_s = _time_ago(row.get("first_seen"))

        rows += (
            f"<tr>"
            f'<td class="dt-name">{name_cell}</td>'
            f"<td>{status_cell}</td>"
            f"<td>{ip}</td>"
            f'<td><span style="font-size:10px;color:#2e3f5e">{mac}</span></td>'
            f"<td>{lat_cell}</td>"
            f'<td><span class="ub {ub_cls}">{ut}%</span></td>'
            f'<td style="color:#2e3f5e;font-size:10px">{first_s}</td>'
            f"</tr>"
        )

    st.markdown(f"""
    <table class="dtbl">
      <thead><tr>
        <th>Device</th><th>Status</th><th>IP</th><th>MAC</th>
        <th>Latency</th><th>Uptime</th><th>First Seen</th>
      </tr></thead>
      <tbody>{rows}</tbody>
    </table>""", unsafe_allow_html=True)

_RISKY = {
    21:   ("FTP",      "high",   "Unencrypted file transfer — credentials in plaintext"),
    23:   ("Telnet",   "high",   "Unencrypted remote shell — credentials in plaintext"),
    445:  ("SMB",      "high",   "Windows file sharing — common ransomware entry point"),
    3389: ("RDP",      "high",   "Remote desktop — frequent brute-force target"),
    7547: ("TR-069",   "high",   "ISP management port — publicly known remote exploits"),
    554:  ("RTSP",     "medium", "Camera/video stream — verify access is intentional"),
    8080: ("HTTP-alt", "medium", "Unencrypted web service on non-standard port"),
}

ports_df, ports_ts = data_utils.load_recent_ports()
if not ports_df.empty:
    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
    ts_str = _html.escape(str(ports_ts))
    st.markdown(
        f'<div class="sec">OPEN PORTS &nbsp;·&nbsp; SCAN AT {ts_str}</div>',
        unsafe_allow_html=True,
    )

    _seen_risky = set()
    risky_hits  = []
    for _, r in ports_df.iterrows():
        p = int(r["port"])
        if p in _RISKY and p not in _seen_risky:
            _seen_risky.add(p)
            risky_hits.append((p, _RISKY[p]))
    if risky_hits:
        callout_rows = ""
        for port, (svc, level, note) in risky_hits:
            clr = "#ff3366" if level == "high" else "#fbbf24"
            callout_rows += (
                f'<div class="alert-row a-{"down" if level == "high" else "slow"}">'
                f'⚠ &nbsp; Port <b style="color:{clr}">{port} {svc}</b>'
                f' &nbsp;·&nbsp; {_html.escape(note)}'
                f'</div>'
            )
        st.markdown(f'<div style="margin-bottom:12px">{callout_rows}</div>', unsafe_allow_html=True)

    mac_to_label = (
        dict(zip(summary["mac"], summary["label"])) if not summary.empty else {}
    )
    ports_df = ports_df.copy()
    if config.PUBLIC_MODE:
        ports_df["_device"] = ports_df["mac"].map(
            lambda m: mac_to_label.get(
                data_utils.mask_mac(m) if ":" in m else data_utils.mask_ip(m), "Device"
            )
        )
    else:
        ports_df["_device"] = ports_df["mac"].map(lambda m: mac_to_label.get(m, m))

    show_mac_p = not config.PUBLIC_MODE
    mac_th_p   = "<th>MAC</th>" if show_mac_p else ""
    p_rows = ""
    for _, r in ports_df.iterrows():
        dev  = _html.escape(str(r.get("_device", "—")))
        mac  = _html.escape(str(r.get("mac",     "—")))
        port = int(r["port"])
        svc  = _html.escape(str(r.get("service", "?")))
        mac_td_p = (
            f'<td><span style="font-size:10px;color:#2e3f5e">{mac}</span></td>'
            if show_mac_p else ""
        )
        p_rows += (
            f"<tr>"
            f"<td>{dev}</td>"
            f"{mac_td_p}"
            f'<td class="p-port">{port}</td>'
            f'<td class="p-svc">{svc}</td>'
            f"</tr>"
        )

    st.markdown(f"""
    <table class="ptbl">
      <thead><tr><th>Device</th>{mac_th_p}<th>Port</th><th>Service</th></tr></thead>
      <tbody>{p_rows}</tbody>
    </table>""", unsafe_allow_html=True)
