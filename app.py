import io
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from sections import (
    render_education_model,
    render_mf_distribution,
    render_momentum_returns,
)

st.set_page_config(
    page_title="Quantify India | Diagnostics & Three Pillars",
    page_icon="📊",
    layout="wide",
)

st.markdown(
    """
    <style>
        .stApp { background-color: #121212; color: #F5F5F5; }
        [data-testid="stSidebar"] { background-color: #1A1A1A; border-right: 1px solid #2A2A2A; }
        h1, h2, h3 { color: #FF6600 !important; }
        .card {
            background-color: #1E1E1E;
            border-left: 4px solid #FF6600;
            border-radius: 8px;
            padding: 16px;
            margin-bottom: 10px;
        }
        .label { font-size: 12px; color: #AAAAAA; text-transform: uppercase; }
        .val { font-size: 26px; font-weight: 700; color: #FFFFFF; }
    </style>
    """,
    unsafe_allow_html=True,
)

RETURNS_FILE = "Private Access Returns.csv"

SAMPLE_HOLDINGS_CSV = """Scheme_or_Stock,Category,Allocation_Pct,Est_Nifty50_Overlap_Pct,Est_Beta
SBI Bluechip / Large Cap,Large Cap,25,72,0.95
ICICI Pru Flexi Cap,Flexi Cap,20,58,1.02
HDFC Mid-Cap Opportunities,Mid Cap,20,24,1.12
Nippon India Small Cap,Small Cap,15,12,1.25
Kotak Equity Arbitrage / Debt,Hybrid/Debt,20,8,0.25
"""

st.markdown("##### QUANTIFY INDIA • ARN-243977")
st.title("Engine v1: Portfolio Diagnostics & Quantify India Overview")
st.caption("Educational workspace with >30-day lagged historical percentage series.")

with st.sidebar:
    st.header("Stress Parameters")
    corpus = st.number_input("Portfolio Value (₹)", min_value=100_000, value=5_000_000, step=100_000)
    stress_dd = st.slider("Stress Drawdown (%)", 10, 70, 35, 5)
    recovery_cagr = st.slider("Assumed Recovery Return (% p.a.)", 8, 25, 14, 1)
    st.markdown("---")
    st.caption("Edit each business pillar independently inside `sections/`.")

tab1, tab2 = st.tabs([
    "1. Portfolio Diagnostics (CSV)",
    "2. Three Businesses & Track Record",
])

with tab1:
    col_u, col_d = st.columns([3, 1])
    with col_u:
        uploaded = st.file_uploader(
            "Upload holdings CSV (Scheme_or_Stock, Category, Allocation_Pct)",
            type=["csv"],
        )
    with col_d:
        st.download_button(
            "Sample CSV",
            data=SAMPLE_HOLDINGS_CSV,
            file_name="quantify_sample_holdings.csv",
            mime="text/csv",
        )

    df_h = pd.read_csv(uploaded) if uploaded else pd.read_csv(io.StringIO(SAMPLE_HOLDINGS_CSV))

    rename_map = {}
    for c in df_h.columns:
        lc = str(c).strip().lower()
        if "alloc" in lc or "weight" in lc or ("pct" in lc and "overlap" not in lc):
            rename_map[c] = "Allocation_Pct"
        elif "overlap" in lc:
            rename_map[c] = "Est_Nifty50_Overlap_Pct"
        elif "beta" in lc:
            rename_map[c] = "Est_Beta"
        elif "cat" in lc:
            rename_map[c] = "Category"
        elif any(k in lc for k in ["name", "scheme", "stock", "fund", "symbol"]):
            rename_map[c] = "Scheme_or_Stock"
    df_h = df_h.rename(columns=rename_map)

    if "Scheme_or_Stock" not in df_h.columns:
        df_h["Scheme_or_Stock"] = [f"Holding {i + 1}" for i in range(len(df_h))]
    if "Category" not in df_h.columns:
        df_h["Category"] = "Equity"
    if "Allocation_Pct" not in df_h.columns:
        df_h["Allocation_Pct"] = round(100.0 / len(df_h), 2)
    if "Est_Nifty50_Overlap_Pct" not in df_h.columns:
        df_h["Est_Nifty50_Overlap_Pct"] = 40.0
    if "Est_Beta" not in df_h.columns:
        df_h["Est_Beta"] = 1.0

    df_h["Allocation_Pct"] = pd.to_numeric(df_h["Allocation_Pct"], errors="coerce").fillna(0.0)
    df_h["Est_Nifty50_Overlap_Pct"] = pd.to_numeric(
        df_h["Est_Nifty50_Overlap_Pct"], errors="coerce"
    ).fillna(0.0)
    df_h["Est_Beta"] = pd.to_numeric(df_h["Est_Beta"], errors="coerce").fillna(1.0)

    total_alloc = float(df_h["Allocation_Pct"].sum())
    weights = df_h["Allocation_Pct"] / (total_alloc if total_alloc > 0 else 1.0)
    implied_overlap = float((weights * df_h["Est_Nifty50_Overlap_Pct"]).sum())
    portfolio_beta = float((weights * df_h["Est_Beta"]).sum())
    req_gain_pct = (1.0 / (1.0 - stress_dd / 100.0) - 1.0) * 100.0
    yrs_recovery = np.log(1.0 + req_gain_pct / 100.0) / np.log(1.0 + recovery_cagr / 100.0)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f'<div class="card"><div class="label">Holdings Count</div><div class="val">{len(df_h)}</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="card"><div class="label">Closet-Index Overlap</div><div class="val">{implied_overlap:.1f}%</div></div>', unsafe_allow_html=True)
    with c3:
        st.markdown(f'<div class="card"><div class="label">Weighted Beta</div><div class="val">{portfolio_beta:.2f}</div></div>', unsafe_allow_html=True)
    with c4:
        st.markdown(f'<div class="card"><div class="label">Recovery @ {recovery_cagr}%</div><div class="val">{yrs_recovery:.1f} yrs</div></div>', unsafe_allow_html=True)

    if abs(total_alloc - 100.0) > 1.0:
        st.warning(f"Allocations sum to {total_alloc:.1f}% (normalized to 100% for diagnostic ratios).")

    left, right = st.columns([1.25, 1])
    with left:
        st.subheader("Allocation vs. Implied Benchmark Overlap")
        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(name="Allocation %", x=df_h["Scheme_or_Stock"], y=df_h["Allocation_Pct"], marker_color="#FF6600"))
        fig_bar.add_trace(go.Bar(name="Est. Nifty 50 Overlap %", x=df_h["Scheme_or_Stock"], y=df_h["Est_Nifty50_Overlap_Pct"], marker_color="#666666"))
        fig_bar.update_layout(barmode="group", template="plotly_dark", paper_bgcolor="#121212", plot_bgcolor="#121212", height=360)
        st.plotly_chart(fig_bar, use_container_width=True)

    with right:
        st.subheader("Category Mix")
        cat_df = df_h.groupby("Category", as_index=False)["Allocation_Pct"].sum()
        fig_pie = go.Figure(data=[go.Pie(labels=cat_df["Category"], values=cat_df["Allocation_Pct"], hole=0.55)])
        fig_pie.update_layout(template="plotly_dark", paper_bgcolor="#121212", height=360)
        st.plotly_chart(fig_pie, use_container_width=True)

    st.subheader("Diagnostic Table")
    st.dataframe(df_h, use_container_width=True, hide_index=True)
    st.caption(f"Stress loss estimate on ₹{corpus:,.0f} at {stress_dd}% drawdown: ₹{corpus * stress_dd / 100:,.0f}.")

with tab2:
    render_mf_distribution()
    st.divider()
    render_momentum_returns(RETURNS_FILE)
    st.divider()
    render_education_model()

st.markdown("---")
st.caption(
    "Quantify India | AMFI-registered Mutual Fund Distributor (ARN-243977). "
    "Historical percentage series for educational illustration only; not investment advice or a guarantee of future returns."
)
