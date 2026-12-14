"""
Generate publication-quality matplotlib charts in reports/figures/
and a zero-dependency offline interactive Power BI-style HTML dashboard
in dashboard/food_delivery_dashboard.html with live cross-filtering slicers
and restaurant drill-down.

Project: Food Delivery Analysis (HCI / NASSCOM)
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
FIGURES_DIR = BASE_DIR / "reports" / "figures"
DASHBOARD_DIR = BASE_DIR / "dashboard"


def generate_figures(clean_df: pd.DataFrame) -> list[Path]:
    """Generate static EDA and KPI figures for reports and README."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")
    saved: list[Path] = []

    sql_out = PROCESSED_DIR / "sql_outputs"
    top10 = pd.read_csv(sql_out / "top10_restaurants.csv")
    delay_df = pd.read_csv(sql_out / "delay_causes.csv")
    wt_df = pd.read_csv(sql_out / "weather_traffic.csv")
    hourly_df = pd.read_csv(sql_out / "hourly_trend.csv")

    # 1. Top 10 Restaurants Ranking
    fig, ax = plt.subplots(figsize=(10, 5.5))
    plot_top = top10.sort_values("avg_restaurant_rating", ascending=True)
    bars = ax.barh(plot_top["restaurant_name"], plot_top["avg_restaurant_rating"], color="#1F4E78", edgecolor="none")
    ax.set_xlim(3.5, 5.0)
    ax.set_xlabel("Average Restaurant Rating (1 - 5)")
    ax.set_title("Top 10 Restaurants by Rating & Delivery Speed (Min 50 Orders)", fontweight="bold", pad=12)
    for bar, (_, row) in zip(bars, plot_top.iterrows()):
        ax.text(
            bar.get_width() + 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{row['avg_restaurant_rating']:.2f}/5  |  {row['avg_delivery_time_min']:.1f} min  ({int(row['total_orders'])} orders)",
            va="center",
            fontsize=8.5,
            color="#222222",
        )
    plt.tight_layout()
    p1 = FIGURES_DIR / "01_top10_restaurants.png"
    fig.savefig(p1, dpi=160)
    plt.close(fig)
    saved.append(p1)

    # 2. Delay Causes Breakdown (Delayed orders only + On Time context)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    delayed_only = delay_df[delay_df["delay_cause"] != "On Time"].sort_values("order_count", ascending=True)
    ax1.barh(delayed_only["delay_cause"], delayed_only["order_count"], color="#D95F02")
    ax1.set_title("Delayed Orders by Root Cause", fontweight="bold")
    ax1.set_xlabel("Number of Delayed Orders")
    for idx, (_, r) in enumerate(delayed_only.iterrows()):
        ax1.text(r["order_count"] + 8, idx, f"{int(r['order_count'])} ({r['pct_of_all_orders']:.1f}%)", va="center", fontsize=8.5)
    ax1.set_xlim(0, delayed_only["order_count"].max() * 1.28)

    ax2.barh(delayed_only["delay_cause"], delayed_only["avg_delay_minutes"], color="#7570B3")
    ax2.set_title("Average Delay Severity (Minutes Over SLA)", fontweight="bold")
    ax2.set_xlabel("Avg Delay Minutes")
    for idx, (_, r) in enumerate(delayed_only.iterrows()):
        ax2.text(r["avg_delay_minutes"] + 0.3, idx, f"{r['avg_delay_minutes']:.1f} min", va="center", fontsize=8.5)
    ax2.set_xlim(0, delayed_only["avg_delay_minutes"].max() * 1.25)

    plt.tight_layout()
    p2 = FIGURES_DIR / "02_delay_causes_breakdown.png"
    fig.savefig(p2, dpi=160)
    plt.close(fig)
    saved.append(p2)

    # 3. Delivery Time Distribution & SLA Split
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    sns.histplot(
        data=clean_df,
        x="delivery_time_min",
        hue="is_on_time",
        bins=32,
        palette={1: "#1B9E77", 0: "#D95F02"},
        alpha=0.75,
        ax=ax,
    )
    ax.axvline(clean_df["delivery_time_min"].mean(), color="#1F4E78", linestyle="--", linewidth=1.8,
               label=f"Mean: {clean_df['delivery_time_min'].mean():.1f} min")
    ax.set_title("Clean Delivery Time Distribution (On-Time vs Delayed)", fontweight="bold")
    ax.set_xlabel("Delivery Time (Minutes)")
    ax.set_ylabel("Order Count")
    ax.legend(title="SLA Status (1=On Time, 0=Delayed)")
    plt.tight_layout()
    p3 = FIGURES_DIR / "03_delivery_time_distribution.png"
    fig.savefig(p3, dpi=160)
    plt.close(fig)
    saved.append(p3)

    # 4. Weather x Traffic Heatmap
    pivot = wt_df.pivot(index="weather_condition", columns="traffic_density", values="avg_delivery_time_min")
    col_order = [c for c in ["Low", "Medium", "High", "Jam"] if c in pivot.columns]
    pivot = pivot[col_order]
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    sns.heatmap(pivot, annot=True, fmt=".1f", cmap="YlOrRd", linewidths=0.5, ax=ax, cbar_kws={"label": "Avg Delivery (min)"})
    ax.set_title("Average Delivery Time (min) by Weather & Traffic Density", fontweight="bold")
    ax.set_xlabel("Traffic Density")
    ax.set_ylabel("Weather Condition")
    plt.tight_layout()
    p4 = FIGURES_DIR / "04_weather_traffic_heatmap.png"
    fig.savefig(p4, dpi=160)
    plt.close(fig)
    saved.append(p4)

    # 5. Hourly Orders & Delay Rate Trend
    fig, ax1 = plt.subplots(figsize=(10, 4.6))
    ax1.bar(hourly_df["order_hour"], hourly_df["total_orders"], color="#4C72B0", alpha=0.78, label="Total Orders")
    ax1.set_xlabel("Hour of Day (24h)")
    ax1.set_ylabel("Order Volume", color="#4C72B0")
    ax1.set_xticks(hourly_df["order_hour"])

    ax2 = ax1.twinx()
    ax2.plot(hourly_df["order_hour"], hourly_df["delay_rate_pct"], color="#C44E52", marker="o", linewidth=2.2, label="Delay Rate %")
    ax2.set_ylabel("Delay Rate (%)", color="#C44E52")
    ax1.set_title("Hourly Order Volume vs Delay Rate (Lunch & Dinner Peak Surge)", fontweight="bold")
    plt.tight_layout()
    p5 = FIGURES_DIR / "05_hourly_order_and_delay_trend.png"
    fig.savefig(p5, dpi=160)
    plt.close(fig)
    saved.append(p5)

    return saved


def build_interactive_dashboard(clean_df: pd.DataFrame) -> Path:
    """
    Build a fully self-contained, offline-capable interactive HTML dashboard
    with Power BI-style slicers, KPI cards, Top 10 ranking, delay causes,
    hourly trend, and restaurant drill-down.
    """
    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
    with (PROCESSED_DIR / "data_quality_metrics.json").open(encoding="utf-8") as f:
        dq_metrics = json.load(f)

    # Compact order records payload for fast client-side slicing across ~5,000 rows
    cols = [
        "order_id", "order_date", "order_hour", "restaurant_id", "restaurant_name",
        "city", "cuisine", "weather_condition", "traffic_density",
        "prep_time_min", "delivery_time_min", "promised_sla_min", "delay_minutes",
        "is_on_time", "delay_cause", "restaurant_rating", "delivery_rating",
        "net_order_value_inr", "vehicle_type"
    ]
    records_df = clean_df[cols].copy()
    records_df["restaurant_rating"] = records_df["restaurant_rating"].where(records_df["restaurant_rating"].notna(), None)
    records_df["delivery_rating"] = records_df["delivery_rating"].where(records_df["delivery_rating"].notna(), None)

    payload = {
        "orders": records_df.to_dict(orient="records"),
        "dq": dq_metrics,
    }
    data_json = json.dumps(payload, separators=(",", ":"))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Food Delivery Analysis Dashboard — HCI / NASSCOM</title>
<style>
  :root {{
    --bg: #f3f6fa;
    --card: #ffffff;
    --navy: #1f4e78;
    --navy-dark: #143654;
    --accent: #0ea5e9;
    --teal: #10b981;
    --amber: #f59e0b;
    --red: #ef4444;
    --text: #1e293b;
    --muted: #64748b;
    --border: #e2e8f0;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    background: var(--bg);
    color: var(--text);
  }}
  header {{
    background: linear-gradient(135deg, var(--navy-dark), var(--navy));
    color: #fff;
    padding: 18px 28px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.12);
  }}
  header h1 {{ margin: 0; font-size: 1.35rem; font-weight: 700; }}
  header p {{ margin: 4px 0 0; font-size: 0.85rem; opacity: 0.88; }}
  .badge {{
    background: rgba(255,255,255,0.16);
    padding: 6px 12px;
    border-radius: 999px;
    font-size: 0.8rem;
    font-weight: 600;
  }}
  .container {{ max-width: 1440px; margin: 0 auto; padding: 18px 24px 36px; }}
  .slicers {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px 16px;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(165px, 1fr));
    gap: 12px;
    align-items: end;
    margin-bottom: 18px;
    box-shadow: 0 1px 4px rgba(15,23,42,0.04);
  }}
  .slicer label {{
    display: block;
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--muted);
    margin-bottom: 5px;
  }}
  .slicer select {{
    width: 100%;
    padding: 8px 10px;
    border-radius: 7px;
    border: 1px solid #cbd5e1;
    background: #fff;
    font-size: 0.88rem;
    color: var(--text);
  }}
  .btn-reset {{
    padding: 9px 14px;
    border: none;
    border-radius: 7px;
    background: var(--navy);
    color: #fff;
    font-weight: 600;
    cursor: pointer;
    font-size: 0.86rem;
  }}
  .btn-reset:hover {{ background: var(--navy-dark); }}
  .kpis {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 14px;
    margin-bottom: 18px;
  }}
  .kpi {{
    background: var(--card);
    border: 1px solid var(--border);
    border-left: 4px solid var(--navy);
    border-radius: 10px;
    padding: 14px 16px;
    box-shadow: 0 1px 4px rgba(15,23,42,0.04);
  }}
  .kpi.teal {{ border-left-color: var(--teal); }}
  .kpi.amber {{ border-left-color: var(--amber); }}
  .kpi.sky {{ border-left-color: var(--accent); }}
  .kpi .label {{ font-size: 0.78rem; color: var(--muted); font-weight: 600; text-transform: uppercase; }}
  .kpi .value {{ font-size: 1.65rem; font-weight: 700; margin: 4px 0 2px; color: var(--navy-dark); }}
  .kpi .sub {{ font-size: 0.76rem; color: var(--muted); }}
  .grid-2 {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(460px, 1fr));
    gap: 16px;
    margin-bottom: 18px;
  }}
  .panel {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px 18px;
    box-shadow: 0 1px 4px rgba(15,23,42,0.04);
  }}
  .panel h2 {{
    margin: 0 0 4px;
    font-size: 1rem;
    color: var(--navy-dark);
  }}
  .panel .subtitle {{
    font-size: 0.8rem;
    color: var(--muted);
    margin-bottom: 12px;
  }}
  .bar-row {{
    display: grid;
    grid-template-columns: 175px 1fr 130px;
    align-items: center;
    gap: 10px;
    margin-bottom: 8px;
    font-size: 0.82rem;
    cursor: pointer;
    padding: 3px 4px;
    border-radius: 6px;
  }}
  .bar-row:hover {{ background: #f1f5f9; }}
  .bar-row.selected {{ background: #e0f2fe; outline: 1px solid #38bdf8; }}
  .bar-label {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-weight: 600; }}
  .bar-track {{ height: 14px; background: #e2e8f0; border-radius: 999px; overflow: hidden; }}
  .bar-fill {{ height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--navy), var(--accent)); }}
  .bar-fill.orange {{ background: linear-gradient(90deg, #ea580c, #f59e0b); }}
  .bar-val {{ text-align: right; color: var(--muted); font-variant-numeric: tabular-nums; font-size: 0.78rem; }}
  .table-wrap {{ overflow-x: auto; max-height: 360px; overflow-y: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.83rem; }}
  th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }}
  th {{ position: sticky; top: 0; background: #f8fafc; color: var(--navy-dark); font-weight: 700; }}
  tr.clickable {{ cursor: pointer; }}
  tr.clickable:hover {{ background: #f1f5f9; }}
  tr.active-row {{ background: #e0f2fe !important; }}
  .pill {{
    display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.74rem; font-weight: 600;
  }}
  .pill-good {{ background: #dcfce7; color: #166534; }}
  .pill-warn {{ background: #fef3c7; color: #92400e; }}
  .pill-bad {{ background: #fee2e2; color: #991b1b; }}
  .dq-strip {{
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 0.8rem;
    color: #1e3a8a;
    margin-bottom: 16px;
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
  }}
  svg {{ width: 100%; height: auto; display: block; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Food Delivery Analysis — Operations &amp; Restaurant Performance</h1>
    <p>HCI / NASSCOM Industry-Grade Analytics Project &bull; Interactive Slicers &amp; Restaurant Drill-Down</p>
  </div>
  <div class="badge" id="filterStatus">Showing All Clean Orders</div>
</header>

<div class="container">
  <div class="dq-strip" id="dqStrip"></div>

  <div class="slicers">
    <div class="slicer">
      <label for="sCity">City</label>
      <select id="sCity"><option value="ALL">All Cities</option></select>
    </div>
    <div class="slicer">
      <label for="sCuisine">Cuisine</label>
      <select id="sCuisine"><option value="ALL">All Cuisines</option></select>
    </div>
    <div class="slicer">
      <label for="sWeather">Weather</label>
      <select id="sWeather"><option value="ALL">All Weather</option></select>
    </div>
    <div class="slicer">
      <label for="sTraffic">Traffic Density</label>
      <select id="sTraffic"><option value="ALL">All Traffic</option></select>
    </div>
    <div class="slicer">
      <label for="sCause">Delay Cause</label>
      <select id="sCause"><option value="ALL">All Causes</option></select>
    </div>
    <div class="slicer">
      <button class="btn-reset" id="btnReset">Reset Slicers &amp; Drill-Down</button>
    </div>
  </div>

  <div class="kpis">
    <div class="kpi">
      <div class="label">Total Orders</div>
      <div class="value" id="kpiOrders">-</div>
      <div class="sub" id="kpiOrdersSub">-</div>
    </div>
    <div class="kpi sky">
      <div class="label">Avg Delivery Time</div>
      <div class="value" id="kpiAvgTime">-</div>
      <div class="sub" id="kpiPrepTime">-</div>
    </div>
    <div class="kpi teal">
      <div class="label">Avg Restaurant Rating</div>
      <div class="value" id="kpiRestRating">-</div>
      <div class="sub" id="kpiDelivRating">-</div>
    </div>
    <div class="kpi amber">
      <div class="label">On-Time SLA %</div>
      <div class="value" id="kpiSla">-</div>
      <div class="sub" id="kpiDelayedCount">-</div>
    </div>
    <div class="kpi">
      <div class="label">Net Order Revenue</div>
      <div class="value" id="kpiRevenue">-</div>
      <div class="sub" id="kpiAov">-</div>
    </div>
  </div>

  <div class="grid-2">
    <div class="panel">
      <h2>Top 10 Restaurants Ranking</h2>
      <div class="subtitle">Ranked by avg rating &amp; speed. Click any restaurant bar to drill down below.</div>
      <div id="top10Chart"></div>
    </div>
    <div class="panel">
      <h2>Delay Causes Summary</h2>
      <div class="subtitle">Breakdown of operational delay root causes &amp; average extra minutes over SLA.</div>
      <div id="delayChart"></div>
    </div>
  </div>

  <div class="grid-2">
    <div class="panel">
      <h2>Hourly Order Volume &amp; Delay Rate</h2>
      <div class="subtitle">Peak lunch (12–13h) and dinner (19–21h) surge impact on SLA delays.</div>
      <svg id="hourlySvg" viewBox="0 0 640 240"></svg>
    </div>
    <div class="panel">
      <h2>Restaurant Performance Drill-Down Table</h2>
      <div class="subtitle" id="drillSubtitle">Click a restaurant row to inspect its delay causes &amp; recent orders.</div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Restaurant</th>
              <th>City</th>
              <th>Cuisine</th>
              <th>Orders</th>
              <th>Avg Time</th>
              <th>Rating</th>
              <th>On-Time %</th>
            </tr>
          </thead>
          <tbody id="restTableBody"></tbody>
        </table>
      </div>
    </div>
  </div>

  <div class="panel" id="drillPanel" style="display:none;">
    <h2 id="drillTitle">Restaurant Drill-Down</h2>
    <div class="subtitle" id="drillStats"></div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Order ID</th>
            <th>Date &amp; Hour</th>
            <th>Weather / Traffic</th>
            <th>Distance (km)</th>
            <th>Prep + Delivery (min)</th>
            <th>Delay Cause</th>
            <th>Rest. Rating</th>
            <th>Net Value (INR)</th>
          </tr>
        </thead>
        <tbody id="drillOrdersBody"></tbody>
      </table>
    </div>
  </div>
</div>

<script>
const RAW_PAYLOAD = {data_json};
const ALL_ORDERS = RAW_PAYLOAD.orders;
const DQ = RAW_PAYLOAD.dq;

let selectedRestaurantId = null;

function populateSelect(id, values) {{
  const sel = document.getElementById(id);
  values.sort().forEach(v => {{
    const opt = document.createElement("option");
    opt.value = v;
    opt.textContent = v;
    sel.appendChild(opt);
  }});
}}

function renderDqBanner() {{
  document.getElementById("dqStrip").innerHTML = `
    <span><strong>Data Reconciliation:</strong> Raw: ${{DQ.raw_row_count.toLocaleString()}}</span>
    <span>Duplicates Removed: ${{DQ.duplicate_orders_removed}}</span>
    <span>Invalid Time (&le;0/Null): ${{DQ.invalid_delivery_time_removed}}</span>
    <span>Extreme Outliers (&gt;${{DQ.max_valid_delivery_threshold_min}}m): ${{DQ.extreme_delivery_outliers_removed}}</span>
    <span>Missing Ratings Flagged: ${{DQ.missing_restaurant_rating_count}} rest / ${{DQ.missing_delivery_rating_count}} deliv</span>
    <span><strong>Clean Analytical Orders:</strong> ${{DQ.clean_row_count.toLocaleString()}}</span>
  `;
}}

function initSlicers() {{
  populateSelect("sCity", [...new Set(ALL_ORDERS.map(o => o.city))]);
  populateSelect("sCuisine", [...new Set(ALL_ORDERS.map(o => o.cuisine))]);
  populateSelect("sWeather", [...new Set(ALL_ORDERS.map(o => o.weather_condition))]);
  populateSelect("sTraffic", [...new Set(ALL_ORDERS.map(o => o.traffic_density))]);
  populateSelect("sCause", [...new Set(ALL_ORDERS.map(o => o.delay_cause))]);

  ["sCity", "sCuisine", "sWeather", "sTraffic", "sCause"].forEach(id => {{
    document.getElementById(id).addEventListener("change", () => {{
      selectedRestaurantId = null;
      renderAll();
    }});
  }});

  document.getElementById("btnReset").addEventListener("click", () => {{
    ["sCity", "sCuisine", "sWeather", "sTraffic", "sCause"].forEach(id => {{
      document.getElementById(id).value = "ALL";
    }});
    selectedRestaurantId = null;
    renderAll();
  }});
}}

function getFilteredOrders() {{
  const city = document.getElementById("sCity").value;
  const cuisine = document.getElementById("sCuisine").value;
  const weather = document.getElementById("sWeather").value;
  const traffic = document.getElementById("sTraffic").value;
  const cause = document.getElementById("sCause").value;

  return ALL_ORDERS.filter(o =>
    (city === "ALL" || o.city === city) &&
    (cuisine === "ALL" || o.cuisine === cuisine) &&
    (weather === "ALL" || o.weather_condition === weather) &&
    (traffic === "ALL" || o.traffic_density === traffic) &&
    (cause === "ALL" || o.delay_cause === cause)
  );
}}

function avg(arr) {{
  if (!arr.length) return 0;
  return arr.reduce((a, b) => a + b, 0) / arr.length;
}}

function aggregateRestaurants(orders) {{
  const map = new Map();
  for (const o of orders) {{
    if (!map.has(o.restaurant_id)) {{
      map.set(o.restaurant_id, {{
        restaurant_id: o.restaurant_id,
        restaurant_name: o.restaurant_name,
        city: o.city,
        cuisine: o.cuisine,
        orders: 0,
        deliverySum: 0,
        ratingSum: 0,
        ratingCount: 0,
        onTimeCount: 0,
        revenueSum: 0
      }});
    }}
    const r = map.get(o.restaurant_id);
    r.orders += 1;
    r.deliverySum += o.delivery_time_min;
    r.onTimeCount += o.is_on_time;
    r.revenueSum += o.net_order_value_inr;
    if (o.restaurant_rating !== null && o.restaurant_rating !== undefined) {{
      r.ratingSum += o.restaurant_rating;
      r.ratingCount += 1;
    }}
  }}
  return [...map.values()].map(r => ({{
    ...r,
    avgDelivery: r.deliverySum / r.orders,
    avgRating: r.ratingCount ? r.ratingSum / r.ratingCount : 0,
    onTimePct: (100 * r.onTimeCount) / r.orders
  }})).sort((a, b) => b.avgRating - a.avgRating || a.avgDelivery - b.avgDelivery || b.orders - a.orders);
}}

function renderHourlyChart(orders) {{
  const svg = document.getElementById("hourlySvg");
  const byHour = new Map();
  for (let h = 8; h <= 23; h++) byHour.set(h, {{ hour: h, total: 0, delayed: 0 }});
  for (const o of orders) {{
    const slot = byHour.get(o.order_hour);
    if (slot) {{
      slot.total += 1;
      slot.delayed += (1 - o.is_on_time);
    }}
  }}
  const data = [...byHour.values()];
  const maxOrders = Math.max(10, ...data.map(d => d.total));
  const w = 640, h = 240, padL = 42, padR = 42, padT = 20, padB = 34;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;
  const barW = plotW / data.length * 0.65;

  let out = `<line x1="${{padL}}" y1="${{padT + plotH}}" x2="${{w - padR}}" y2="${{padT + plotH}}" stroke="#cbd5e1"/>`;
  let pts = [];

  data.forEach((d, i) => {{
    const xCenter = padL + (i + 0.5) * (plotW / data.length);
    const barH = (d.total / maxOrders) * plotH;
    const x = xCenter - barW / 2;
    const y = padT + plotH - barH;
    out += `<rect x="${{x.toFixed(1)}}" y="${{y.toFixed(1)}}" width="${{barW.toFixed(1)}}" height="${{barH.toFixed(1)}}" rx="3" fill="#4c72b0" opacity="0.8">
      <title>${{d.hour}}:00 — ${{d.total}} orders</title></rect>`;

    const delayPct = d.total ? (100 * d.delayed / d.total) : 0;
    const ly = padT + plotH - (delayPct / 100) * plotH;
    pts.push(`${{xCenter.toFixed(1)}},${{ly.toFixed(1)}}`);

    out += `<text x="${{xCenter.toFixed(1)}}" y="${{h - 12}}" font-size="10" text-anchor="middle" fill="#64748b">${{d.hour}}</text>`;
  }});

  out += `<polyline fill="none" stroke="#ef4444" stroke-width="2.5" points="${{pts.join(" ")}}"/>`;
  pts.forEach((pt, i) => {{
    const [cx, cy] = pt.split(",");
    const d = data[i];
    const delayPct = d.total ? (100 * d.delayed / d.total).toFixed(1) : "0.0";
    out += `<circle cx="${{cx}}" cy="${{cy}}" r="3.5" fill="#ef4444"><title>${{d.hour}}:00 — Delay Rate: ${{delayPct}}%</title></circle>`;
  }});

  out += `<text x="${{padL}}" y="12" font-size="10" fill="#4c72b0" font-weight="600">Bars: Orders</text>`;
  out += `<text x="${{w - padR}}" y="12" font-size="10" fill="#ef4444" text-anchor="end" font-weight="600">Line: Delay Rate % (0-100%)</text>`;
  svg.innerHTML = out;
}}

function renderDrillDown(orders, restStats) {{
  const panel = document.getElementById("drillPanel");
  if (!selectedRestaurantId) {{
    panel.style.display = "none";
    return;
  }}
  const rInfo = restStats.find(r => r.restaurant_id === selectedRestaurantId);
  const sub = orders.filter(o => o.restaurant_id === selectedRestaurantId);
  if (!rInfo || !sub.length) {{
    panel.style.display = "none";
    return;
  }}
  panel.style.display = "block";
  document.getElementById("drillTitle").textContent = `Drill-Down: ${{rInfo.restaurant_name}} (${{rInfo.city}} • ${{rInfo.cuisine}})`;
  document.getElementById("drillStats").textContent =
    `${{sub.length}} filtered orders • Avg Delivery: ${{rInfo.avgDelivery.toFixed(2)}} min • Avg Rating: ${{rInfo.avgRating.toFixed(2)}} ★ • On-Time SLA: ${{rInfo.onTimePct.toFixed(1)}}% (showing latest 25 orders)`;

  const tbody = document.getElementById("drillOrdersBody");
  tbody.innerHTML = sub.slice(-25).reverse().map(o => `
    <tr>
      <td>${{o.order_id}}</td>
      <td>${{o.order_date}} (${{String(o.order_hour).padStart(2, "0")}}:00)</td>
      <td>${{o.weather_condition}} / ${{o.traffic_density}}</td>
      <td>${{o.distance_km.toFixed(1)}}</td>
      <td>${{o.prep_time_min}} + ${{o.delivery_time_min}}m</td>
      <td>${{o.delay_cause}}</td>
      <td>${{o.restaurant_rating !== null ? o.restaurant_rating.toFixed(1) + " ★" : "Missing"}}</td>
      <td>₹${{o.net_order_value_inr.toFixed(2)}}</td>
    </tr>
  `).join("");
}}

function renderAll() {{
  const orders = getFilteredOrders();
  document.getElementById("filterStatus").textContent = `Showing ${{orders.length.toLocaleString()}} of ${{ALL_ORDERS.length.toLocaleString()}} Clean Orders`;

  const restRatings = orders.map(o => o.restaurant_rating).filter(v => v !== null && v !== undefined);
  const delivRatings = orders.map(o => o.delivery_rating).filter(v => v !== null && v !== undefined);
  const onTimeCount = orders.reduce((s, o) => s + o.is_on_time, 0);
  const revSum = orders.reduce((s, o) => s + o.net_order_value_inr, 0);

  document.getElementById("kpiOrders").textContent = orders.length.toLocaleString();
  document.getElementById("kpiOrdersSub").textContent = `${{new Set(orders.map(o => o.restaurant_id)).size}} active restaurants`;
  document.getElementById("kpiAvgTime").textContent = orders.length ? `${{avg(orders.map(o => o.delivery_time_min)).toFixed(1)}} min` : "-";
  document.getElementById("kpiPrepTime").textContent = orders.length ? `Avg Prep: ${{avg(orders.map(o => o.prep_time_min)).toFixed(1)}} min` : "-";
  document.getElementById("kpiRestRating").textContent = restRatings.length ? `${{avg(restRatings).toFixed(2)}} ★` : "-";
  document.getElementById("kpiDelivRating").textContent = delivRatings.length ? `Delivery Rating: ${{avg(delivRatings).toFixed(2)}} ★` : "No ratings";
  document.getElementById("kpiSla").textContent = orders.length ? `${{(100 * onTimeCount / orders.length).toFixed(1)}}%` : "-";
  document.getElementById("kpiDelayedCount").textContent = `${{(orders.length - onTimeCount).toLocaleString()}} delayed orders`;
  document.getElementById("kpiRevenue").textContent = `₹${{(revSum / 100000).toFixed(2)}}L`;
  document.getElementById("kpiAov").textContent = orders.length ? `AOV: ₹${{(revSum / orders.length).toFixed(0)}}` : "-";

  // Restaurant stats & Top 10
  const restStats = aggregateRestaurants(orders);
  const minOrders = orders.length >= 1000 ? 50 : 1;
  const top10 = restStats.filter(r => r.orders >= minOrders).slice(0, 10);

  document.getElementById("top10Chart").innerHTML = top10.length ? top10.map((r, i) => `
    <div class="bar-row ${{selectedRestaurantId === r.restaurant_id ? "selected" : ""}}" onclick="selectRestaurant('${{r.restaurant_id}}')">
      <div class="bar-label" title="${{r.restaurant_name}}">${{i + 1}}. ${{r.restaurant_name}}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${{Math.min(100, (r.avgRating / 5) * 100).toFixed(1)}}%"></div></div>
      <div class="bar-val">${{r.avgRating.toFixed(2)}} ★ &bull; ${{r.avgDelivery.toFixed(1)}}m</div>
    </div>
  `).join("") : "<p>No restaurants match current filter criteria.</p>";

  // Delay causes
  const causeMap = new Map();
  for (const o of orders) {{
    if (!causeMap.has(o.delay_cause)) causeMap.set(o.delay_cause, {{ cause: o.delay_cause, count: 0, delaySum: 0 }});
    const c = causeMap.get(o.delay_cause);
    c.count += 1;
    c.delaySum += o.delay_minutes;
  }}
  const causes = [...causeMap.values()].sort((a, b) => b.count - a.count);
  const maxCause = Math.max(1, ...causes.map(c => c.count));
  document.getElementById("delayChart").innerHTML = causes.map(c => `
    <div class="bar-row">
      <div class="bar-label">${{c.cause}}</div>
      <div class="bar-track"><div class="bar-fill ${{c.cause === "On Time" ? "" : "orange"}}" style="width:${{((c.count / maxCause) * 100).toFixed(1)}}%"></div></div>
      <div class="bar-val">${{c.count.toLocaleString()}} (${{((100 * c.count) / Math.max(1, orders.length)).toFixed(1)}}%) &bull; +${{(c.delaySum / c.count).toFixed(1)}}m</div>
    </div>
  `).join("");

  renderHourlyChart(orders);

  // Full restaurant table
  document.getElementById("restTableBody").innerHTML = restStats.map((r, idx) => {{
    const pillCls = r.onTimePct >= 65 ? "pill-good" : (r.onTimePct >= 45 ? "pill-warn" : "pill-bad");
    return `
      <tr class="clickable ${{selectedRestaurantId === r.restaurant_id ? "active-row" : ""}}" onclick="selectRestaurant('${{r.restaurant_id}}')">
        <td>${{idx + 1}}</td>
        <td><strong>${{r.restaurant_name}}</strong></td>
        <td>${{r.city}}</td>
        <td>${{r.cuisine}}</td>
        <td>${{r.orders}}</td>
        <td>${{r.avgDelivery.toFixed(2)}} min</td>
        <td>${{r.avgRating.toFixed(2)}} ★</td>
        <td><span class="pill ${{pillCls}}">${{r.onTimePct.toFixed(1)}}%</span></td>
      </tr>
    `;
  }}).join("");

  renderDrillDown(orders, restStats);
}}

window.selectRestaurant = function(rid) {{
  selectedRestaurantId = (selectedRestaurantId === rid) ? null : rid;
  renderAll();
}};

renderDqBanner();
initSlicers();
renderAll();
</script>
</body>
</html>
"""
    out_path = DASHBOARD_DIR / "food_delivery_dashboard.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"Interactive dashboard built: {out_path}")
    return out_path


def run_visuals() -> None:
    clean_df = pd.read_csv(PROCESSED_DIR / "cleaned_food_delivery_orders.csv")
    figs = generate_figures(clean_df)
    dash = build_interactive_dashboard(clean_df)
    print(f"Generated {len(figs)} figures and dashboard at {dash}")


if __name__ == "__main__":
    run_visuals()
