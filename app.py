import io
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Quantify India | Diagnostics & Track Record",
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


def _parse_dates_explicit(raw_dates: pd.Series) -> pd.Series:
    cleaned = raw_dates.fillna("").astype(str).str.strip().str.strip('"').str.strip("'")
    out = pd.Series([pd.NaT] * len(cleaned), index=cleaned.index, dtype="object")

    # 1. Indian/day-first dash dates (e.g., 01-01-2021, 01-11-2026)
    m_dmy_dash = cleaned.str.fullmatch(r"\d{1,2}-\d{1,2}-\d{4}")
    if m_dmy_dash.any():
        out.loc[m_dmy_dash] = pd.to_datetime(
            cleaned.loc[m_dmy_dash], format="%d-%m-%Y", errors="coerce"
        )

    # 2. ISO dates (e.g., 2021-01-01)
    m_iso = out.isna() & cleaned.str.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}")
    if m_iso.any():
        out.loc[m_iso] = pd.to_datetime(cleaned.loc[m_iso], format="%Y-%m-%d", errors="coerce")

    # 3. Year-month (e.g., 2021-01 or 2021/01)
    m_ym = out.isna() & cleaned.str.fullmatch(r"\d{4}[-/]\d{1,2}")
    if m_ym.any():
        out.loc[m_ym] = pd.to_datetime(
            cleaned.loc[m_ym].str.replace("/", "-", regex=False) + "-01", errors="coerce"
        )

    # 4. Excel 5-digit serial numbers
    m_ser = out.isna() & cleaned.str.fullmatch(r"\d{5}")
    if m_ser.any():
        out.loc[m_ser] = pd.to_datetime(
            cleaned.loc[m_ser].astype(int), unit="D", origin="1899-12-30", errors="coerce"
        )

    # 5. Fallback for remaining non-empty date strings
    m_rem = out.isna() & cleaned.ne("")
    if m_rem.any():
        out.loc[m_rem] = pd.to_datetime(cleaned.loc[m_rem], format="mixed", errors="coerce")

    dt = pd.to_datetime(out, errors="coerce")
    bad = dt.notna() & ((dt.dt.year < 1990) | (dt.dt.year > 2050))
    if bad.any():
        dt = dt.where(~bad, pd.NaT)
    return dt


@st.cache_data
def load_returns_csv(path: str) -> pd.DataFrame:
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        raw_lines = f.readlines()

    header_idx = 0
    for i, line in enumerate(raw_lines[:15]):
        low = line.lower()
        if any(k in low for k in ["month", "date", "period"]) and any(
            k in low for k in ["return", "ret", "pnl", "perf", "%"]
        ):
            header_idx = i
            break

    df = pd.read_csv(
        path,
        dtype=str,
        encoding="utf-8-sig",
        sep=None,
        engine="python",
        skiprows=header_idx,
    )
    df.columns = [str(c).replace("\ufeff", "").strip() for c in df.columns]
    df = df.dropna(how="all")

    date_candidates = [
        c for c in df.columns if any(k in c.lower() for k in ["month", "date", "period"])
    ]
    ret_candidates = [
        c for c in df.columns if any(k in c.lower() for k in ["return", "ret", "pnl", "perf"])
    ]
    date_col = date_candidates[0] if date_candidates else df.columns[0]
    ret_col = ret_candidates[0] if ret_candidates else df.columns[min(1, len(df.columns) - 1)]

    parsed_dates = _parse_dates_explicit(df[date_col])

    raw_rets = df[ret_col].fillna("").astype(str).str.strip()
    has_pct = raw_rets.str.contains("%", regex=False)
    cleaned_rets = (
        raw_rets.str.replace("%", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.replace("₹", "", regex=False)
        .str.strip()
    )
    parsed_rets = pd.to_numeric(cleaned_rets, errors="coerce")
    parsed_rets = np.where(has_pct, parsed_rets / 100.0, parsed_rets)

    out = pd.DataFrame({"Month": parsed_dates, "Return": parsed_rets}).dropna()
    out["Month"] = pd.to_datetime(out["Month"].dt.strftime("%Y-%m-01"), format="%Y-%m-%d")
    out = out.sort_values("Month").drop_duplicates(subset=["Month"], keep="last").reset_index(drop=True)

    # If unlabelled decimals were entered as whole percentages (e.g., 3.29 instead of 0.0329)
    if not out.empty and (not has_pct.any()) and out["Return"].abs().max() > 1.0:
        out["Return"] = out["Return"] / 100.0

    return out


st.markdown("##### QUANTIFY INDIA • ARN-243977")
st.title("Engine v1: Portfolio Diagnostics & Historical Track Record")
st.caption("Educational diagnostic workspace using historical percentage series (>30-day lag context).")

with st.sidebar:
    st.header("Stress Parameters")
    corpus = st.number_input("Portfolio Value (₹)", min_value=100_000, value=5_000_000, step=100_000)
    stress_dd = st.slider("Stress Drawdown (%)", 10, 70, 35, 5)
    recovery_cagr = st.slider("Assumed Recovery Return (% p.a.)", 8, 25, 14, 1)
    st.markdown("---")
    st.caption("Keep uploaded CSVs free of personal/client identifiers when using a public app.")

tab1, tab2 = st.tabs([
    "1. Portfolio Diagnostics (CSV)",
    "2. Track Record (2021–2026)",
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
    hhi = float((weights**2).sum() * 10000.0)
    implied_overlap = float((weights * df_h["Est_Nifty50_Overlap_Pct"]).sum())
    portfolio_beta = float((weights * df_h["Est_Beta"]).sum())
    req_gain_pct = (1.0 / (1.0 - stress_dd / 100.0) - 1.0) * 100.0
    yrs_recovery = np.log(1.0 + req_gain_pct / 100.0) / np.log(1.0 + recovery_cagr / 100.0)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            f'<div class="card"><div class="label">Holdings Count</div><div class="val">{len(df_h)}</div></div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f'<div class="card"><div class="label">Closet-Index Overlap</div><div class="val">{implied_overlap:.1f}%</div></div>',
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f'<div class="card"><div class="label">Weighted Beta</div><div class="val">{portfolio_beta:.2f}</div></div>',
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            f'<div class="card"><div class="label">Recovery @ {recovery_cagr}%</div><div class="val">{yrs_recovery:.1f} yrs</div></div>',
            unsafe_allow_html=True,
        )

    if abs(total_alloc - 100.0) > 1.0:
        st.warning(f"Allocations sum to {total_alloc:.1f}% (normalized to 100% for diagnostic ratios).")

    left, right = st.columns([1.25, 1])
    with left:
        st.subheader("Allocation vs. Implied Benchmark Overlap")
        fig_bar = go.Figure()
        fig_bar.add_trace(
            go.Bar(
                name="Allocation %",
                x=df_h["Scheme_or_Stock"],
                y=df_h["Allocation_Pct"],
                marker_color="#FF6600",
            )
        )
        fig_bar.add_trace(
            go.Bar(
                name="Est. Nifty 50 Overlap %",
                x=df_h["Scheme_or_Stock"],
                y=df_h["Est_Nifty50_Overlap_Pct"],
                marker_color="#666666",
            )
        )
        fig_bar.update_layout(
            barmode="group",
            template="plotly_dark",
            paper_bgcolor="#121212",
            plot_bgcolor="#121212",
            height=360,
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with right:
        st.subheader("Category Mix")
        cat_df = df_h.groupby("Category", as_index=False)["Allocation_Pct"].sum()
        fig_pie = go.Figure(
            data=[
                go.Pie(
                    labels=cat_df["Category"],
                    values=cat_df["Allocation_Pct"],
                    hole=0.55,
                )
            ]
        )
        fig_pie.update_layout(
            template="plotly_dark",
            paper_bgcolor="#121212",
            height=360,
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    st.subheader("Diagnostic Table")
    st.dataframe(df_h, use_container_width=True, hide_index=True)

with tab2:
    try:
        perf_df = load_returns_csv(RETURNS_FILE)
    except Exception as exc:
        st.error(f"Could not read `{RETURNS_FILE}`: {exc}")
        st.stop()

    if perf_df.empty:
        st.error(f"`{RETURNS_FILE}` loaded with 0 valid rows.")
        st.stop()

    perf_df["Equity"] = (1.0 + perf_df["Return"]).cumprod()
    perf_df["Drawdown_Pct"] = (perf_df["Equity"] / perf_df["Equity"].cummax() - 1.0) * 100.0
    perf_df["Return_Pct"] = perf_df["Return"] * 100.0
    x_dates = perf_df["Month"].dt.strftime("%Y-%m-%d")

    n_m = len(perf_df)
    cum_mult = float(perf_df["Equity"].iloc[-1])
    cagr = (cum_mult ** (12.0 / n_m) - 1.0) * 100.0
    max_dd = float(perf_df["Drawdown_Pct"].min())
    vol_ann = float(perf_df["Return"].std(ddof=1) * np.sqrt(12.0) * 100.0)

    start_lbl = perf_df["Month"].min().strftime("%b %Y")
    end_lbl = perf_df["Month"].max().strftime("%b %Y")
    st.caption(f"Loaded **{n_m} monthly observations** ({start_lbl} – {end_lbl}) from `{RETURNS_FILE}`.")

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            f'<div class="card"><div class="label">Cumulative Multiple</div><div class="val">{cum_mult:.2f}x</div></div>',
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f'<div class="card"><div class="label">Annualized (CAGR)</div><div class="val">{cagr:.1f}%</div></div>',
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f'<div class="card"><div class="label">Max Drawdown</div><div class="val">{max_dd:.1f}%</div></div>',
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f'<div class="card"><div class="label">Ann. Volatility</div><div class="val">{vol_ann:.1f}%</div></div>',
            unsafe_allow_html=True,
        )

    st.subheader("Monthly Returns (%)")
    bar_colors = ["#FF6600" if r >= 0 else "#666666" for r in perf_df["Return_Pct"]]
    fig_m = go.Figure(
        data=[
            go.Bar(
                x=x_dates,
                y=perf_df["Return_Pct"],
                marker_color=bar_colors,
                name="Monthly Return (%)",
            )
        ]
    )
    fig_m.update_layout(
        template="plotly_dark",
        paper_bgcolor="#121212",
        plot_bgcolor="#121212",
        height=320,
        yaxis_title="Return (%)",
        xaxis=dict(type="date", tickformat="%b %Y"),
    )
    st.plotly_chart(fig_m, use_container_width=True)

    st.subheader("Cumulative Growth Multiple (1.0 = Start)")
    fig_eq = go.Figure(
        data=[
            go.Scatter(
                x=x_dates,
                y=perf_df["Equity"],
                mode="lines",
                line=dict(color="#FF6600", width=2.8),
                name="Indexed Growth",
            )
        ]
    )
    fig_eq.update_layout(
        template="plotly_dark",
        paper_bgcolor="#121212",
        plot_bgcolor="#121212",
        height=300,
        yaxis_title="Growth Multiple",
        xaxis=dict(type="date", tickformat="%b %Y"),
    )
    st.plotly_chart(fig_eq, use_container_width=True)

    perf_df["Year"] = perf_df["Month"].dt.year
    annual_tbl = (
        perf_df.groupby("Year")["Return"]
        .apply(lambda s: round(((1.0 + s).prod() - 1.0) * 100.0, 2))
        .reset_index(name="Annual_Return_Pct")
    )
    st.subheader("Annual Compounded Returns (%)")
    st.dataframe(annual_tbl, use_container_width=True, hide_index=True)

st.markdown("---")
st.caption(
    "Quantify India | AMFI-registered Mutual Fund Distributor (ARN-243977). "
    "Historical percentage series for educational illustration only; not investment advice or a guarantee of future returns."
)
