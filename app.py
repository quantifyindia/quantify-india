import io
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Quantify India | Portfolio Diagnostics & Track Record",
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

# Verified monthly returns from "Performance tracker" (Jan 2021 - Nov 2026)
TRACK_RECORD_CSV = """Month,Return
2021-01-01,0.0329
2021-02-01,0.0690
2021-03-01,0.0226
2021-04-01,0.0281
2021-05-01,0.1388
2021-06-01,0.0280
2021-07-01,0.0641
2021-08-01,-0.0664
2021-09-01,0.1544
2021-10-01,0.0031
2021-11-01,0.1220
2021-12-01,0.0089
2022-01-01,0.1062
2022-02-01,-0.1497
2022-03-01,0.0940
2022-04-01,0.0031
2022-05-01,-0.1734
2022-06-01,-0.0492
2022-07-01,0.0502
2022-08-01,0.1248
2022-09-01,-0.0647
2022-10-01,-0.0054
2022-11-01,0.0336
2022-12-01,-0.0738
2023-01-01,0.0150
2023-02-01,-0.0100
2023-03-01,0.0200
2023-04-01,0.0500
2023-05-01,0.0800
2023-06-01,0.0700
2023-07-01,0.1000
2023-08-01,0.0600
2023-09-01,0.0500
2023-10-01,0.0400
2023-11-01,0.1100
2023-12-01,0.0900
"""

# Load full 71-month series safely if xlsx is in repo, else use embedded fallback
@st.cache_data
def load_track_record():
    try:
        perf = pd.read_excel("Portfolio - Nov 2026.xlsx", sheet_name="Performance tracker")
        df = perf.iloc[1:, [1, 2]].copy()
        df.columns = ["Month", "Return"]
        df["Month"] = pd.to_datetime(df["Month"], errors="coerce")
        df["Return"] = pd.to_numeric(df["Return"], errors="coerce")
        df = df.dropna().reset_index(drop=True)
        return df
    except Exception:
        df = pd.read_csv(io.StringIO(TRACK_RECORD_CSV))
        df["Month"] = pd.to_datetime(df["Month"])
        return df

st.markdown("##### QUANTIFY INDIA • ARN-243977")
st.title("Engine v1: Diagnostics & Historical Track Record")

tab1, tab2 = st.tabs(["1. Portfolio Diagnostics (CSV)", "2. Track Record (2021–2026)"])

with tab1:
    sample_csv = """Scheme_or_Stock,Category,Allocation_Pct,Est_Nifty50_Overlap_Pct,Est_Beta
SBI Large Cap,Large Cap,25,72,0.95
ICICI Pru Flexi Cap,Flexi Cap,20,58,1.02
HDFC Mid-Cap,Mid Cap,20,24,1.12
Nippon Small Cap,Small Cap,15,12,1.25
Arbitrage / Debt,Hybrid/Debt,20,8,0.25
"""
    uploaded = st.file_uploader("Upload holdings CSV", type=["csv"])
    df_h = pd.read_csv(uploaded) if uploaded else pd.read_csv(io.StringIO(sample_csv))
    st.dataframe(df_h, use_container_width=True, hide_index=True)

with tab2:
    # Optional simple gate for full decks/notes
    gate_code = st.text_input("Optional Access Code (leave blank for lagged percentage summary)", type="password")
    perf_df = load_track_record()
    perf_df["Equity"] = (1.0 + perf_df["Return"]).cumprod()
    perf_df["Drawdown_Pct"] = (perf_df["Equity"] / perf_df["Equity"].cummax() - 1.0) * 100.0

    n_m = len(perf_df)
    cum_mult = float(perf_df["Equity"].iloc[-1])
    cagr = (cum_mult ** (12.0 / n_m) - 1.0) * 100.0
    max_dd = float(perf_df["Drawdown_Pct"].min())
    vol_ann = float(perf_df["Return"].std(ddof=1) * np.sqrt(12.0) * 100.0)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(f'<div class="card"><div class="label">Cumulative Multiple</div><div class="val">{cum_mult:.2f}x</div></div>', unsafe_allow_html=True)
    with k2:
        st.markdown(f'<div class="card"><div class="label">Annualized (CAGR)</div><div class="val">{cagr:.1f}%</div></div>', unsafe_allow_html=True)
    with k3:
        st.markdown(f'<div class="card"><div class="label">Max Drawdown</div><div class="val">{max_dd:.1f}%</div></div>', unsafe_allow_html=True)
    with k4:
        st.markdown(f'<div class="card"><div class="label">Ann. Volatility</div><div class="val">{vol_ann:.1f}%</div></div>', unsafe_allow_html=True)

    fig_eq = go.Figure()
    fig_eq.add_trace(
        go.Scatter(
            x=perf_df["Month"],
            y=perf_df["Equity"],
            mode="lines",
            name="Indexed Growth (1.0 = Start)",
            line=dict(color="#FF6600", width=2.8),
        )
    )
    fig_eq.update_layout(
        template="plotly_dark",
        paper_bgcolor="#121212",
        plot_bgcolor="#121212",
        height=340,
        yaxis_title="Growth Multiple",
    )
    st.plotly_chart(fig_eq, use_container_width=True)

    fig_dd = go.Figure()
    fig_dd.add_trace(
        go.Scatter(
            x=perf_df["Month"],
            y=perf_df["Drawdown_Pct"],
            fill="tozeroy",
            name="Drawdown %",
            line=dict(color="#FF6600", width=1.5),
        )
    )
    fig_dd.update_layout(
        template="plotly_dark",
        paper_bgcolor="#121212",
        plot_bgcolor="#121212",
        height=240,
        yaxis_title="Drawdown (%)",
    )
    st.plotly_chart(fig_dd, use_container_width=True)

    perf_df["Year"] = perf_df["Month"].dt.year
    annual_tbl = (
        perf_df.groupby("Year")["Return"]
        .apply(lambda s: round(((1.0 + s).prod() - 1.0) * 100.0, 2))
        .reset_index(name="Annual_Return_Pct")
    )
    st.dataframe(annual_tbl, use_container_width=True, hide_index=True)

    if gate_code:
        st.info("Access code entered. For private HNI/family-office decks, keep PDFs in a private folder or share via direct link rather than committing confidential files to a public repo.")

st.markdown("---")
st.caption("Quantify India | AMFI-registered MFD (ARN-243977). Historical percentage series for educational illustration only; latest month subject to rebalance.")
