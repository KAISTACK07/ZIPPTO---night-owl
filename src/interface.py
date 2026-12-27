"""Shared presentation components for the published Night Owl aggregates."""
from base64 import b64encode
from functools import lru_cache
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ASSETS = Path(__file__).resolve().parents[1] / "assets"
COLORS = {"navy": "#241943", "teal": "#00856D", "mint": "#D4FAEC", "orange": "#D67915",
          "red": "#DF345E", "blue": "#7040E8", "muted": "#67617A"}
TABS = ["Overview", "Experiment", "Cities & stores", "Operations", "Scenarios", "Data quality", "Responsible AI"]
ICONS = {
    "overview": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    "experiment": '<path d="M8 3h8m-6 0v7L4 19q-1 2 2 2h12q3 0 2-2l-6-9V3M8 14h8"/>',
    "city": '<path d="M4 21V4h10v17m0-13h6v13M2 21h20M8 8h2m-2 4h2m-2 4h2"/>',
    "ops": '<path d="M2 12h5l3-9 4 18 3-9h5"/>',
    "tune": '<path d="M3 7h5m5 0h8M3 17h8m5 0h5"/><circle cx="10" cy="7" r="2.5"/><circle cx="14" cy="17" r="2.5"/>',
    "data": '<ellipse cx="12" cy="5.5" rx="8" ry="3"/><path d="M4 5v13c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/>',
    "shield": '<path d="M12 2 3.5 5.3V11q0 7 8.5 11 8.5-4 8.5-11V5.3zM8.5 12l2.5 2.5 4.7-5"/>',
    "bag": '<path d="M4 7h16l1 13q0 1-2 1H5q-2 0-2-1zM8 10V6a4 4 0 0 1 8 0v4"/>',
    "share": '<path d="M20.5 14A9 9 0 1 1 10 3.5V14zM14 2.5V10h7.5A9 9 0 0 0 14 2.5z"/>',
    "wallet": '<rect x="3" y="6" width="18" height="14" rx="3"/><path d="M3 9Q3 6 6 5L16 2v4m5 5h-5a2 2 0 0 0 0 4h5"/>',
    "rupee": '<path d="M6 4h12M6 9h12M6 4h4a5 5 0 0 1 0 10H6l8 7"/>',
    "moon": '<path d="M20.7 15A9.1 9.1 0 0 1 9 3.3 9.1 9.1 0 1 0 20.7 15ZM18 2v6m-3-3h6"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18"/>',
    "pin": '<path d="M20 10q0 4-8 12Q4 14 4 10a8 8 0 1 1 16 0z"/><circle cx="12" cy="10" r="3"/>',
}


def icon(name, color="currentColor"):
    return (f'<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" '
            f'stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" '
            f'xmlns="http://www.w3.org/2000/svg">{ICONS[name]}</svg>')


@lru_cache(maxsize=1)
def stylesheet():
    def encoded(data):
        return b64encode(data).decode("ascii")

    css = (ASSETS / "dashboard.css").read_text(encoding="utf-8")
    css = css.replace("JAKARTA_FONT", encoded((ASSETS / "jakarta.woff2").read_bytes()))
    css = css.replace("CITY_ART", encoded((ASSETS / "night-shift.svg").read_bytes()))
    for index, name in enumerate(("overview", "experiment", "city", "ops", "tune", "data", "shield"), 1):
        img = encoded(icon(name, "black").encode())
        css += (f'.st-key-sections [role=tab]:nth-of-type({index})::before'
                f'{{mask-image:url(data:image/svg+xml;base64,{img})}}')
    return f"<style>{css}</style>"


def header():
    st.html(stylesheet())
    with st.container(horizontal=True, vertical_alignment="center", key="masthead"):
        st.html(f'<div class="identity"><b>zippto</b><span>Night Owl<small>Live demo</small></span></div>')
        ask = st.popover("Ask Night Owl", icon=":material/auto_awesome:", type="primary", key="ask")
        export = st.popover("Export", icon=":material/download:", key="export")
    return ask, export


def banner(period, cities, stores):
    st.html(f"""<section class="sky">
        <div class="kicker">{icon("moon")} NIGHT DELIVERY &nbsp; / &nbsp; 12–4 AM IST</div>
        <h1>Night shift overview</h1>
        <p class="hero-lead">Demand, delivery economics and the path to break-even.</p>
        <div class="scope"><span>{icon("calendar")}{escape(period)}</span>
        <span>{icon("pin")}{cities} cities · {stores} stores</span></div>
    </section>""")


def recommendation(closest, kpis, money):
    """Show the network-wide recommendation before the interactive filters."""
    st.html(f"""<section class="verdict" aria-label="Network-wide pilot recommendation">
        <div class="verdict-copy">
          <span class="verdict-kicker">PILOT DECISION <span>· ENTIRE NETWORK</span></span>
          <h2>Optimize the pilot. Test {escape(str(closest.city))} first.</h2>
          <p>Keep existing delivery fees and trial targeted improvements in the city closest to break-even.</p>
        </div>
        <div class="verdict-facts">
          <div><b class="negative">{escape(money(kpis["night_contribution"]))}</b><span>Night contribution</span></div>
          <div><b class="target">+{closest.required_additional_orders:,.0f}</b><span>{escape(str(closest.city))} orders to break even</span></div>
          <div><b class="negative">{escape(money(kpis["variable_contribution_effect_per_assigned"], 2))}</b><span>Offer effect / assigned customer</span></div>
        </div>
    </section>""")


def heading(title, detail):
    st.html(f'<div class="section-title"><h2>{escape(title)}</h2><p>{escape(detail)}</p></div>')


def chart(fig, height=360):
    """Use the same axes, spacing and tooltip typography across the dashboard."""
    title = fig.layout.title.text
    if title:
        st.markdown(f"##### {title}")
    fig.update_layout(template="plotly_white", title=None, height=height,
                      margin=dict(l=8, r=16, t=16, b=8), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Jakarta, sans-serif",
                      size=12, color=COLORS["navy"]), legend_title_text="",
                      legend=dict(orientation="h", y=-.25, x=0),
                      hoverlabel=dict(bgcolor="#271945", font_color="#ffffff", bordercolor="#271945"))
    fig.update_xaxes(automargin=True, showgrid=False, tickfont_color="#655E7A", title_font_size=12)
    fig.update_yaxes(automargin=True, gridcolor="#E8E4F1", griddash="dot", tickfont_color="#655E7A",
                     zerolinecolor="#D6CFE8", title_font_size=12)
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False, "scrollZoom": False})


def night_weeks(hourly, weekly):
    """Match delivered night volume to the all-hours total for the same ISO week."""
    nights = hourly.loc[hourly.hour.between(0, 3)].groupby("week")[["orders", "contribution"]].sum()
    nights["share"] = 100 * nights.orders / weekly.set_index("week").orders.replace(0, float("nan"))
    nights["unit"] = nights.contribution / nights.orders.replace(0, float("nan"))
    nights["start"] = pd.to_datetime(nights.index + "-1", format="%G-W%V-%u")
    return nights


def spark(values, color):
    if len(values) < 2 or values.isna().any():
        return ""
    y = 27 - 22 * (values - values.min()) / (values.max() - values.min() or 1)
    dots = " ".join(f"{i*94/(len(y)-1):.1f},{v:.1f}" for i, v in enumerate(y))
    return (f'<svg aria-hidden="true" viewBox="0 0 100 34" class="spark" fill="{color}">'
            f'<polygon opacity=".10" points="0,34 {dots} 94,34"/>'
            f'<polyline points="{dots}" stroke="{color}" stroke-width="2.5" stroke-linejoin="round" fill="none"/>'
            f'<circle cx="94" cy="{y.iloc[-1]:.1f}" r="3.2"/></svg>')


def highlights(night, kpis, series, money):
    tiles = [
        ("Night orders", f"{night.orders:,.0f}", "Delivered", "bag", "orders", "#6834D9"),
        ("Night order share", f"{kpis['night_order_share_pct_since_launch']:.2f}%", "Of all orders", "share", "share", "#16709E"),
        ("Night contribution", money(kpis["night_contribution"]), "After store costs", "wallet", "contribution", "#CA2856"),
        ("Contribution per night order", money(kpis["night_contribution_per_order"], 2), "Per delivery", "rupee", "unit", "#B56212"),
    ]
    with st.container(key="highlights"):
        for col, (label, value, note, glyph, field, color) in zip(st.columns(4), tiles):
            with col, st.container(key=f"kpi_{glyph}"):
                st.metric(label, value)
                st.html(f'<span class="tile-icon" style="color:{color}">{icon(glyph)}</span>'
                        f'<div class="tile-detail"><span>{note}</span>{spark(series[field], color)}</div>')


def trend(series, money):
    with st.container(horizontal=True, vertical_alignment="center", key="trend-head"):
        st.markdown("#### Weekly trend")
        view = st.segmented_control("Night trend metric", ["Orders", "Contribution"], default="Orders",
                                    label_visibility="collapsed", key="trend_metric")
    if series.empty:
        st.info("Weekly night results are unavailable.")
        return
    count = view != "Contribution"
    y = series.orders if count else series.contribution
    tone = COLORS["blue"] if count else COLORS["red"]
    labels = [f"{v:,.0f}" if count else money(v) for v in y]
    weeks = series.start.dt.strftime("%d %b")
    st.caption(f"{'Delivered night orders' if count else 'Night contribution after store costs'} · Week starting")
    trace = go.Scatter(x=weeks, y=y, mode="lines+markers", customdata=labels,
                       line=dict(color=tone, width=3), marker=dict(size=9, color="white", line=dict(color=tone, width=3)),
                       fill="tozeroy",
                       hovertemplate="Week of %{x}<br><b>%{customdata}</b><extra></extra>")
    rgb = "112,64,232" if count else "223,52,94"
    trace.fillgradient = dict(type="vertical", colorscale=[[0, f"rgba({rgb},0.01)"], [1, f"rgba({rgb},0.22)"]])
    fig = go.Figure(trace)
    pad = max(1, (y.max() - y.min()) * .24)
    fig.update_yaxes(range=[y.min()-pad, y.max()+pad], tickformat=",.0f", tickprefix="" if count else "₹", nticks=5)
    fig.update_xaxes(tickangle=0, nticks=5, type="category")
    fig.update_layout(hovermode="x unified", dragmode=False)
    chart(fig, 228)
    st.caption(f"First week  {labels[0]}   ·   Last week  {labels[-1]}")


def city_gaps(frame):
    st.markdown("#### City break-even gaps")
    st.caption("Extra orders needed at current margins")
    ordered = frame.sort_values("required_volume_improvement_pct")
    rows = []
    for row in ordered.itertuples():
        pct = row.required_volume_improvement_pct
        width = max(0, pct) / max(100, ordered.required_volume_improvement_pct.max()) * 100
        rows.append(f'<div class="market"><span>{escape(row.city)}</span>'
                    f'<span>+{row.required_additional_orders:,.0f} orders</span><b>+{pct:.1f}%</b>'
                    f'<div><i style="width:{width:.2f}%"></i></div></div>')
    st.html('<div class="markets">' + "".join(rows) + '</div>')
    if not ordered.empty:
        st.caption(f"{ordered.iloc[0].city} is closest to break-even.")
