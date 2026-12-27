import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def _parse_dates_explicit(raw_dates: pd.Series) -> pd.Series:
    cleaned = raw_dates.fillna("").astype(str).str.strip().str.strip('"').str.strip("'")
    out = pd.Series([pd.NaT] * len(cleaned), index=cleaned.index, dtype="object")

    m_dmy = cleaned.str.fullmatch(r"\d{1,2}-\d{1,2}-\d{4}")
    if m_dmy.any():
        out.loc[m_dmy] = pd.to_datetime(cleaned.loc[m_dmy], format="%d-%m-%Y", errors="coerce")

    m_iso = out.isna() & cleaned.str.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}")
    if m_iso.any():
        out.loc[m_iso] = pd.to_datetime(cleaned.loc[m_iso], format="%Y-%m-%d", errors="coerce")

    m_ym = out.isna() & cleaned.str.fullmatch(r"\d{4}[-/]\d{1,2}")
    if m_ym.any():
        out.loc[m_ym] = pd.to_datetime(
            cleaned.loc[m_ym].str.replace("/", "-", regex=False) + "-01", errors="coerce"
        )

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

    date_candidates = [c for c in df.columns if any(k in c.lower() for k in ["month", "date", "period"])]
    ret_candidates = [c for c in df.columns if any(k in c.lower() for k in ["return", "ret", "pnl", "perf"])]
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

    if not out.empty and (not has_pct.any()) and out["Return"].abs().max() > 1.0:
        out["Return"] = out["Return"] / 100.0

    return out


def render_momentum_returns(returns_file: str = "Private Access Returns.csv") -> None:
    st.subheader("2. Momentum Investing Track Record (20-Stock Rule-Based Framework)")
    st.markdown(
        """
        **Strategy Idea:** A pre-defined, emotion-free price-trend framework that ranks eligible stocks
        using multi-month trend / moving-average rules and concentrates capital into roughly the **top 20**
        names on a scheduled rebalance cycle—letting winners compound while systematically exiting laggards.
        Historical returns below are percentage-only, lagged (>30-day context), and for illustration only.
        """
    )

    try:
        perf_df = load_returns_csv(returns_file)
    except Exception as exc:
        st.error(f"Could not read `{returns_file}`: {exc}")
        return

    if perf_df.empty:
        st.error(f"`{returns_file}` loaded with 0 valid rows.")
        return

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
    st.caption(f"Loaded **{n_m} monthly observations** ({start_lbl} – {end_lbl}) from `{returns_file}`.")

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(f'<div class="card"><div class="label">Cumulative Multiple</div><div class="val">{cum_mult:.2f}x</div></div>', unsafe_allow_html=True)
    with k2:
        st.markdown(f'<div class="card"><div class="label">Annualized (CAGR)</div><div class="val">{cagr:.1f}%</div></div>', unsafe_allow_html=True)
    with k3:
        st.markdown(f'<div class="card"><div class="label">Max Drawdown</div><div class="val">{max_dd:.1f}%</div></div>', unsafe_allow_html=True)
    with k4:
        st.markdown(f'<div class="card"><div class="label">Ann. Volatility</div><div class="val">{vol_ann:.1f}%</div></div>', unsafe_allow_html=True)

    st.markdown("#### Monthly Returns (%)")
    bar_colors = ["#FF6600" if r >= 0 else "#666666" for r in perf_df["Return_Pct"]]
    fig_m = go.Figure(
        data=[go.Bar(x=x_dates, y=perf_df["Return_Pct"], marker_color=bar_colors, name="Monthly Return (%)")]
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

    st.markdown("#### Cumulative Growth Multiple (1.0 = Start)")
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
    st.markdown("#### Annual Compounded Returns (%)")
    st.dataframe(annual_tbl, use_container_width=True, hide_index=True)
