import streamlit as st

from sections import (
    render_asset_allocation,
    render_education_model,
    render_mf_distribution,
    render_momentum_returns,
)

st.set_page_config(
    page_title="Quantify India | Asset Allocation & Track Record",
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

ASSET_ALLOC_FILE = "Asset Allocation.csv"
RETURNS_FILE = "Private Access Returns.csv"

st.markdown("##### QUANTIFY INDIA • ARN-243977")
st.title("Engine v1: Asset Allocation & Quantify India Overview")
st.caption("Educational workspace with >30-day lagged historical percentage series.")

with st.sidebar:
    st.header("Stress Parameters")
    corpus = st.number_input("Portfolio Value (₹)", min_value=100_000, value=5_000_000, step=100_000)
    stress_dd = st.slider("Stress Drawdown (%)", 10, 70, 35, 5)
    recovery_cagr = st.slider("Assumed Recovery Return (% p.a.)", 8, 25, 14, 1)
    st.markdown("---")
    st.caption("Edit each module independently inside `sections/`.")

tab1, tab2 = st.tabs([
    "1. Asset Allocation",
    "2. Three Businesses & Track Record",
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
    "Historical percentage series for educational illustration only; not investment advice or a guarantee of future returns."
)
