import sys
from pathlib import Path
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

st.set_page_config(
    page_title="Quantify India | Asset Allocation & Systematic Investing",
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
        .label { font-size: 12px; color: #AAAAAA; text-transform: uppercase; letter-spacing: 0.4px; }
        .val { font-size: 26px; font-weight: 700; color: #FFFFFF; }
        .subtitle { color: #BDBDBD; font-size: 15px; margin-top: -8px; margin-bottom: 18px; }
    </style>
    """,
    unsafe_allow_html=True,
)

try:
    from sections import (
        render_asset_allocation,
        render_education_model,
        render_mf_distribution,
        render_momentum_returns,
    )
except ImportError as exc:
    st.error(f"Missing page modules inside `sections/`: {exc}")
    st.stop()

ASSET_ALLOC_FILE = "Asset Allocation.csv"
RETURNS_FILE = "Private Access Returns.csv"

st.markdown("##### AMFI-REGISTERED MUTUAL FUND DISTRIBUTOR • ARN-243977")
st.title("Quantify India")
st.markdown(
    '<div class="subtitle">Asset Allocation, Rule-Based Momentum &amp; Investor Education</div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Portfolio Assumptions")
    corpus = st.number_input("Portfolio Size (₹)", min_value=100_000, value=5_000_000, step=100_000)
    stress_dd = st.slider("Downside Scenario (%)", 10, 70, 35, 5)
    recovery_cagr = st.slider("Recovery Rate (% p.a.)", 8, 25, 14, 1)
    st.markdown("---")
    st.caption("Contact: quantifyindia@gmail.com")

tab1, tab2 = st.tabs([
    "Asset Allocation",
    "Services & Track Record",
])

with tab1:
    render_asset_allocation(
        corpus=float(corpus),
        stress_dd=float(stress_dd),
        recovery_cagr=float(recovery_cagr),
        default_path=ASSET_ALLOC_FILE,
    )

with tab2:
    render_mf_distribution()
    st.divider()
    render_momentum_returns(RETURNS_FILE)
    st.divider()
    render_education_model()

st.markdown("---")
st.caption(
    "Quantify India | AMFI-registered Mutual Fund Distributor (ARN-243977). "
    "All historical data is shown in percentage terms with a >30-day lag for educational illustration only and does not constitute investment advice or a guarantee of future returns."
)
