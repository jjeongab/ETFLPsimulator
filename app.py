import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from simulator import (
    fetch_price_series, generate_intraday_path,
    LPStrategy, PnLTracker, Trade, OrderBook
)

st.set_page_config(page_title="ETF LP Simulator", layout="wide")
st.title("ETF Liquidity Provider (LP) Simulator")
st.caption("Simulates market-making / LP quote submission and daily PnL for ETFs")

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Market Data")
    ticker = st.text_input("ETF Ticker (Yahoo Finance)", value="069500.KS",
                           help="e.g. 069500.KS (KODEX 200), SPY, QQQ")
    period = st.selectbox("Historical Period", ["1mo", "3mo", "6mo", "1y"], index=2)

    st.header("LP Strategy")
    base_spread = st.slider("Base Spread (bps)", 1, 20, 4) / 10_000
    max_inventory = st.number_input("Max Inventory (units)", value=5000, step=500)
    vol_mult = st.slider("Vol Multiplier (spread widening)", 0.5, 5.0, 2.0, step=0.5)
    inv_skew = st.slider("Inventory Skew", 0.0, 1.0, 0.5, step=0.1)

    st.header("Simulation")
    n_ticks = st.slider("Intraday Ticks (minutes)", 60, 390, 390)
    sim_days = st.slider("Simulation Days", 1, 30, 5)
    seed = st.number_input("Random Seed", value=42, step=1)

run = st.button("Run Simulation", type="primary")

# ── Fetch Data ────────────────────────────────────────────────────────────────
@st.cache_data(ttl=3600)
def load_data(ticker, period):
    return fetch_price_series(ticker, period)

with st.spinner("Fetching market data..."):
    try:
        hist = load_data(ticker, period)
        data_ok = True
    except Exception as e:
        st.error(f"Data fetch failed: {e}")
        data_ok = False

if data_ok:
    st.subheader("Historical Overview")
    col1, col2, col3 = st.columns(3)
    col1.metric("Last Close", f"{hist['close'].iloc[-1]:,.2f}")
    col2.metric("30D Realized Vol", f"{hist['realized_vol'].iloc[-1]*100:.1f}%")
    col3.metric("Avg Daily Volume", f"{hist['volume'].mean():,.0f}")

    fig_hist = go.Figure()
    fig_hist.add_trace(go.Scatter(x=hist.index, y=hist["close"], mode="lines", name="Close"))
    fig_hist.update_layout(xaxis_title="Date", yaxis_title="Price", height=250,
                           margin=dict(t=10, b=10))
    st.plotly_chart(fig_hist, use_container_width=True)

    st.divider()

if run and data_ok:
    np.random.seed(int(seed))
    strategy = LPStrategy(
        base_spread_pct=base_spread,
        max_inventory=max_inventory,
        vol_multiplier=vol_mult,
        inventory_skew=inv_skew,
    )

    daily_results = []
    all_mtm = []

    daily_vol = hist["realized_vol"].iloc[-1] / np.sqrt(252)
    S0 = hist["close"].iloc[-1]

    for day in range(sim_days):
        path = generate_intraday_path(S0, daily_vol * np.sqrt(252), n_ticks)
        tracker = PnLTracker()

        for tick, market_price in enumerate(path):
            quote = strategy.compute_quote(
                mid=market_price,
                realized_vol=daily_vol,
                inventory=tracker.inventory,
            )
            action = strategy.should_trade(quote, market_price)
            if action == "buy" and abs(tracker.inventory) < max_inventory:
                tracker.record(Trade(tick, "buy", quote.bid, 100, market_price))
            elif action == "sell" and abs(tracker.inventory) < max_inventory:
                tracker.record(Trade(tick, "sell", quote.ask, 100, market_price))

            all_mtm.append({
                "day": day + 1,
                "tick": tick,
                "price": market_price,
                "mtm": tracker.mark_to_market(market_price),
                "inventory": tracker.inventory,
                "spread": quote.spread,
            })

        S0 = path[-1]
        daily_results.append({
            "Day": day + 1,
            "Trades": len(tracker.trades),
            "Final Inventory": round(tracker.inventory, 0),
            "Realized PnL": round(tracker.realized_pnl(), 2),
            "MtM PnL": round(tracker.mark_to_market(path[-1]), 2),
        })

    mtm_df = pd.DataFrame(all_mtm)
    results_df = pd.DataFrame(daily_results)

    # ── Results ──────────────────────────────────────────────────────────────
    st.subheader("Simulation Results")
    total_pnl = results_df["MtM PnL"].sum()
    total_trades = results_df["Trades"].sum()
    avg_spread = mtm_df["spread"].mean()

    c1, c2, c3 = st.columns(3)
    c1.metric("Total MtM PnL", f"{total_pnl:,.2f}")
    c2.metric("Total Trades", f"{total_trades:,}")
    c3.metric("Avg Spread Quoted", f"{avg_spread:.4f}")

    st.dataframe(results_df, use_container_width=True)

    # ── MtM PnL Chart ────────────────────────────────────────────────────────
    st.subheader("Mark-to-Market PnL Over Simulation")
    fig_pnl = go.Figure()
    for d in range(1, sim_days + 1):
        sub = mtm_df[mtm_df["day"] == d]
        fig_pnl.add_trace(go.Scatter(
            x=sub["tick"], y=sub["mtm"], mode="lines", name=f"Day {d}"
        ))
    fig_pnl.update_layout(xaxis_title="Tick", yaxis_title="MtM PnL", height=350)
    st.plotly_chart(fig_pnl, use_container_width=True)

    # ── Inventory ────────────────────────────────────────────────────────────
    st.subheader("Inventory Position Over Time")
    fig_inv = px.line(
        mtm_df[mtm_df["day"] == sim_days], x="tick", y="inventory",
        title=f"Day {sim_days} Inventory",
    )
    fig_inv.add_hline(y=max_inventory, line_dash="dash", line_color="red",
                      annotation_text="Max Inventory")
    fig_inv.add_hline(y=-max_inventory, line_dash="dash", line_color="red")
    fig_inv.update_layout(height=300)
    st.plotly_chart(fig_inv, use_container_width=True)

    # ── Spread Distribution ──────────────────────────────────────────────────
    st.subheader("Spread Distribution")
    fig_spread = px.histogram(mtm_df, x="spread", nbins=50,
                              title="Distribution of Quoted Spreads")
    fig_spread.update_layout(height=280)
    st.plotly_chart(fig_spread, use_container_width=True)

elif not run:
    st.info("Configure parameters in the sidebar and click **Run Simulation**.")
