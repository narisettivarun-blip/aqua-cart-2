"""Market analytics dashboard (Plotly)."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .. import services
from ..fmt import inr
from .components import T, page_head

TEMPLATE = dict(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=10, r=10, t=40, b=10), height=330)
SEA = ["#22d3ee", "#38bdf8", "#818cf8", "#34d399", "#fbbf24", "#f472b6", "#fb7185"]


def _chart(fig: go.Figure) -> None:
    st.plotly_chart(fig.update_layout(**TEMPLATE), use_container_width=True)


def render_insights() -> None:
    page_head("📈", T("insights_heading"))
    stats = services.platform_stats()
    k = st.columns(5)
    k[0].metric(T("kpi_listings"), stats["total_listings"])
    k[1].metric(T("kpi_available"), stats["available_listings"])
    k[2].metric(T("kpi_sold"), stats["sold_listings"])
    k[3].metric(T("kpi_gmv"), inr(stats["gmv"]))
    k[4].metric(T("kpi_kg"), f"{stats['kg_traded']:,.0f}")

    rows = services.listings_frame_rows()
    if not rows:
        st.info(T("no_data"))
    else:
        df = pd.DataFrame(rows)
        c1, c2 = st.columns(2)
        with c1:
            by = df.groupby("fish_type")["total_kg"].sum().sort_values(ascending=False).reset_index()
            _chart(go.Figure(go.Bar(x=by["fish_type"], y=by["total_kg"], marker_color=SEA[0]))
                   .update_layout(title=f"{T('chart_by_fish')} (kg)"))
        with c2:
            counts = df["status"].value_counts()
            _chart(go.Figure(go.Pie(labels=list(counts.index), values=list(counts.values), hole=0.55,
                                    marker=dict(colors=["#22d3ee", "#f87171"])))
                   .update_layout(title=T("chart_status")))

        c3, c4 = st.columns(2)
        with c3:
            pv = df.dropna(subset=["market_price"]).groupby("fish_type").agg(
                seller=("price_per_kg", "mean"), market=("market_price", "first")).reset_index()
            if pv.empty:
                st.info(T("no_data"))
            else:
                _chart(go.Figure([go.Bar(name="Seller", x=pv["fish_type"], y=pv["seller"], marker_color=SEA[1]),
                                  go.Bar(name=T("market_price"), x=pv["fish_type"], y=pv["market"], marker_color=SEA[4])])
                       .update_layout(barmode="group", title=T("chart_price_vs_market")))
        with c4:
            df["day"] = pd.to_datetime(df["created_at"]).dt.date
            daily = df.groupby("day").size().reset_index(name="n")
            _chart(go.Figure(go.Scatter(x=daily["day"], y=daily["n"], mode="lines+markers",
                                        line=dict(color=SEA[3], width=3), fill="tozeroy"))
                   .update_layout(title=T("chart_daily")))

    names = [p["fish_name"] for p in services.list_prices()]
    if names:
        fish = st.selectbox(T("pick_fish"), names, key="insight_fish")
        hist = services.price_history(fish)
        if len(hist) >= 2:
            _chart(go.Figure(go.Scatter(x=[h["recorded_at"] for h in hist], y=[h["price_per_kg"] for h in hist],
                                        mode="lines+markers", line=dict(color=SEA[0], width=3)))
                   .update_layout(title=f"{T('chart_history')} – {fish} (₹/kg)"))
        else:
            st.info(T("no_data"))
