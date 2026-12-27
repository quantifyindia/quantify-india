import io
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Quantify India | Portfolio Diagnostics v1",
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
        .cta {
            background-color: #1E1E1E;
            border: 1px solid #FF6600;
            border-radius: 8px;
            padding: 18px;
            text-align: center;
            margin-top: 20px;
        }
        .cta a {
            display: inline-block;
            background-color: #FF6600;
            color: #121212 !important;
            font-weight: 700;
            padding: 10px 22px;
            border-radius: 6px;
            text-decoration: none;
            margin-top: 8px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown("##### QUANTIFY INDIA • ARN-243977")
st.title("Engine v1: Portfolio Diagnostics & Overlap")
st.caption("Upload a holdings CSV (or test the sample) to diagnose concentration, overlap, and drawdown recovery math.")

sample_csv = """Scheme_or_Stock,Category,Allocation_Pct,Est_Nifty50_Overlap_Pct,Est_Beta
SBI Bluechip / Large Cap,Large Cap,25,72,0.95
ICICI Pru Flexi Cap,Flexi Cap,20,58,1.02
HDFC Mid-Cap Opportunities,Mid Cap,20,24,1.12
Nippon India Small Cap,Small Cap,15,12,1.25
Kotak Equity Arbitrage / Debt,Hybrid/Debt,20,8,0.25
"""

with st.sidebar:
    st.header("1. Load Holdings")
    uploaded = st.file_uploader("Upload CSV (Scheme_or_Stock, Category, Allocation_Pct)", type=["csv"])
    st.download_button(
        "Download Sample CSV Template",
        data=sample_csv,
        file_name="quantify_sample_holdings.csv",
        mime="text/csv",
    )
    st.markdown("---")
    st.header("2. Stress Parameters")
    corpus = st.number_input("Portfolio Value (₹)", min_value=100_000, value=5_000_000, step=100_000)
    stress_dd = st.slider("Stress Drawdown (%)", 10, 70, 35, 5)
    recovery_cagr = st.slider("Assumed Recovery Return (% p.a.)", 8, 25, 14, 1)

if uploaded is not None:
    df = pd.read_csv(uploaded)
else:
    df = pd.read_csv(io.StringIO(sample_csv))

# Normalize columns safely
rename_map = {}
for c in df.columns:
    lc = c.strip().lower()
    if "alloc" in lc or "weight" in lc or "pct" in lc and "overlap" not in lc:
        rename_map[c] = "Allocation_Pct"
    elif "overlap" in lc:
        rename_map[c] = "Est_Nifty50_Overlap_Pct"
    elif "beta" in lc:
        rename_map[c] = "Est_Beta"
    elif "cat" in lc:
        rename_map[c] = "Category"
    elif "name" in lc or "scheme" in lc or "stock" in lc or "fund" in lc:
        rename_map[c] = "Scheme_or_Stock"
df = df.rename(columns=rename_map)

if "Scheme_or_Stock" not in df.columns:
    df["Scheme_or_Stock"] = [f"Holding {i+1}" for i in range(len(df))]
if "Category" not in df.columns:
    df["Category"] = "Equity"
if "Allocation_Pct" not in df.columns:
    df["Allocation_Pct"] = round(100.0 / len(df), 2)
if "Est_Nifty50_Overlap_Pct" not in df.columns:
    df["Est_Nifty50_Overlap_Pct"] = 40.0
if "Est_Beta" not in df.columns:
    df["Est_Beta"] = 1.0

total_alloc = float(df["Allocation_Pct"].sum())
weights = df["Allocation_Pct"] / (total_alloc if total_alloc else 1.0)
hhi = float((weights ** 2).sum() * 10000)  # Herfindahl concentration index
implied_overlap = float((weights * df["Est_Nifty50_Overlap_Pct"]).sum())
portfolio_beta = float((weights * df["Est_Beta"]).sum())
req_gain_pct = (1.0 / (1.0 - stress_dd / 100.0) - 1.0) * 100.0
yrs_recovery = np.log(1.0 + req_gain_pct / 100.0) / np.log(1.0 + recovery_cagr / 100.0)

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f'<div class="card"><div class="label">Holdings Count</div><div class="val">{len(df)}</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="card"><div class="label">Closet-Index Overlap</div><div class="val">{implied_overlap:.1f}%</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="card"><div class="label">Weighted Beta</div><div class="val">{portfolio_beta:.2f}</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="card"><div class="label">Recovery @ {recovery_cagr}%</div><div class="val">{yrs_recovery:.1f} yrs</div></div>', unsafe_allow_html=True)

if abs(total_alloc - 100.0) > 1.0:
    st.warning(f"Allocations sum to {total_alloc:.1f}% (normalized to 100% for diagnostic ratios).")

left, right = st.columns([1.2, 1])
with left:
    st.subheader("Allocation vs. Implied Benchmark Overlap")
    fig = go.Figure()
    fig.add_trace(go.Bar(name="Allocation %", x=df["Scheme_or_Stock"], y=df["Allocation_Pct"], marker_color="#FF6600"))
    fig.add_trace(go.Bar(name="Est. Nifty 50 Overlap %", x=df["Scheme_or_Stock"], y=df["Est_Nifty50_Overlap_Pct"], marker_color="#666666"))
    fig.update_layout(
        barmode="group",
        template="plotly_dark",
        paper_bgcolor="#121212",
        plot_bgcolor="#121212",
        height=360,
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Category Mix")
    cat_df = df.groupby("Category", as_index=False)["Allocation_Pct"].sum()
    fig_pie = go.Figure(
        data=[go.Pie(labels=cat_df["Category"], values=cat_df["Allocation_Pct"], hole=0.55)]
    )
    fig_pie.update_layout(
        template="plotly_dark",
        paper_bgcolor="#121212",
        height=360,
    )
    st.plotly_chart(fig_pie, use_container_width=True)

st.subheader("Diagnostic Table")
st.dataframe(df, use_container_width=True, hide_index=True)

st.markdown(
    f"""
    <div class="cta">
        <h3 style="margin:0;">Concentration Index (HHI): {hhi:.0f} • Stress Loss on ₹{corpus:,.0f}: ₹{corpus*stress_dd/100:,.0f}</h3>
        <p style="color:#CCCCCC;">Want to review rule-based asset allocation & momentum frameworks live? (Historical data &gt;30d lag)</p>
        <a href="https://topmate.io/quantifyindia/2469665" target="_blank">Jan 3 Session Details (₹999 • 25 Seats)</a>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown("---")
st.caption("Quantify India | AMFI-registered Mutual Fund Distributor (ARN-243977). Educational diagnostics only; no investment advice or return guarantees.")
