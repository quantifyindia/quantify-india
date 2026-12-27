import io
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ASSET_ALLOC_FILE = "Asset Allocation.csv"

SAMPLE_ALLOC_CSV = """Instrument,Allocation,Pre-tax return
Cash,2%,3.00%
Liquid funds/FDs,22%,5.50%
Gold funds,9%,10.00%
Retirement,11%,7.00%
House,3%,0.00%
Mutual funds,16%,12.00%
Equity,37%,20.00%
,,
Instrument,% invested,Pre-tax return
Cash,3%,0.03
Liquid funds/FDs,28%,0.055
Gold funds,7%,0.1
Mutual funds,25%,0.12
Equity,37%,0.2
Total,100%,
"""

DEFENSIVE_KEYS = ("cash", "liquid", "fd", "debt", "arbitrage", "retirement", "ppf", "epf", "bond")
GROWTH_KEYS = ("equity", "mutual", "mf", "stock", "sif", "aif", "pms")
ILLIQUID_KEYS = ("house", "real estate", "property", "land")


def _clean_pct_series(s: pd.Series) -> pd.Series:
    raw = s.fillna("").astype(str).str.strip()
    has_pct = raw.str.contains("%", regex=False)
    nums = pd.to_numeric(
        raw.str.replace("%", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.strip(),
        errors="coerce",
    )
    # Normalize mixed formats: "20%" -> 0.20, "0.2" -> 0.20, "20" -> 0.20
    out = np.where(has_pct, nums / 100.0, np.where(nums > 1.0, nums / 100.0, nums))
    return pd.Series(out, index=s.index, dtype="float64")


def _bucket_instrument(name: str) -> str:
    low = str(name).lower()
    if any(k in low for k in ILLIQUID_KEYS):
        return "Illiquid / Real Asset"
    if any(k in low for k in GROWTH_KEYS):
        return "Growth (Equity / MF)"
    if "gold" in low:
        return "Hedge (Gold)"
    if any(k in low for k in DEFENSIVE_KEYS):
        return "Defensive (Cash / Liquid / Ret.)"
    return "Other"


@st.cache_data
def parse_allocation_tables(raw_text: str) -> dict[str, pd.DataFrame]:
    lines = [ln.strip() for ln in raw_text.splitlines()]
    blocks: list[list[str]] = []
    cur: list[str] = []

    for ln in lines:
        stripped_commas = ln.replace(",", "").strip()
        if not stripped_commas:
            if cur:
                blocks.append(cur)
                cur = []
            continue
        cur.append(ln)
    if cur:
        blocks.append(cur)

    tables: dict[str, pd.DataFrame] = {}
    labels = ["Current Allocation (Full Mix)", "Investable Sleeve (Liquid Mix)"]

    for idx, blk in enumerate(blocks):
        df = pd.read_csv(io.StringIO("\n".join(blk)), dtype=str)
        df.columns = [str(c).replace("\ufeff", "").strip() for c in df.columns]
        if len(df.columns) < 2:
            continue

        inst_col = df.columns[0]
        alloc_col = df.columns[1]
        ret_col = df.columns[2] if len(df.columns) >= 3 else None

        inst = df[inst_col].fillna("").astype(str).str.strip()
        mask_valid = inst.ne("") & ~inst.str.lower().isin(["total", "subtotal", "instrument"])
        df = df[mask_valid].copy()
        if df.empty:
            continue

        alloc = _clean_pct_series(df[alloc_col])
        ret = _clean_pct_series(df[ret_col]) if ret_col else pd.Series(0.0, index=df.index)

        clean_df = pd.DataFrame(
            {
                "Instrument": df[inst_col].str.strip(),
                "Bucket": df[inst_col].str.strip().map(_bucket_instrument),
                "Allocation": alloc,
                "Pre_Tax_Return": ret,
            }
        ).dropna(subset=["Allocation"])
        clean_df["Pre_Tax_Return"] = clean_df["Pre_Tax_Return"].fillna(0.0)

        total_a = float(clean_df["Allocation"].sum())
        if total_a > 0:
            clean_df["Weight"] = clean_df["Allocation"] / total_a
        else:
            clean_df["Weight"] = 0.0

        label = labels[idx] if idx < len(labels) else f"Allocation Table {idx + 1}"
        tables[label] = clean_df.reset_index(drop=True)

    return tables


def render_asset_allocation(
    corpus: float = 5_000_000,
    stress_dd: float = 35.0,
    recovery_cagr: float = 14.0,
    default_path: str = ASSET_ALLOC_FILE,
) -> None:
    st.subheader("1. Asset Allocation Diagnostics")
    st.caption(
        "Evaluates portfolio risk across cash, liquid/FD sleeves, gold, retirement, real assets, and equity—before fund selection."
    )

    col_u, col_d = st.columns([3, 1])
    with col_u:
        uploaded = st.file_uploader(
            "Upload Asset Allocation CSV (optional — defaults to Asset Allocation.csv)",
            type=["csv"],
            key="alloc_csv_uploader",
        )
    with col_d:
        st.download_button(
            "Sample CSV",
            data=SAMPLE_ALLOC_CSV,
            file_name="Asset Allocation.csv",
            mime="text/csv",
        )

    if uploaded is not None:
        raw_text = uploaded.getvalue().decode("utf-8-sig", errors="replace")
        source_lbl = uploaded.name
    else:
        try:
            with open(default_path, "r", encoding="utf-8-sig", errors="replace") as f:
                raw_text = f.read()
            source_lbl = default_path
        except FileNotFoundError:
            raw_text = SAMPLE_ALLOC_CSV
            source_lbl = "Built-in sample (Asset Allocation.csv not found)"

    tables = parse_allocation_tables(raw_text)
    if not tables:
        st.error(f"Could not parse allocation tables from `{source_lbl}`.")
        return

    table_names = list(tables.keys())
    selected_name = st.radio(
        "Allocation View",
        options=table_names,
        horizontal=True,
        key="alloc_view_radio",
    )
    df = tables[selected_name].copy()

    alloc_sum_pct = float(df["Allocation"].sum() * 100.0)
    weighted_ret_pct = float((df["Weight"] * df["Pre_Tax_Return"]).sum() * 100.0)
    growth_pct = float(df.loc[df["Bucket"] == "Growth (Equity / MF)", "Weight"].sum() * 100.0)
    defensive_pct = float(
        df.loc[df["Bucket"].isin(["Defensive (Cash / Liquid / Ret.)", "Hedge (Gold)"]), "Weight"].sum()
        * 100.0
    )

    # Stress-test growth sleeve against the sidebar drawdown slider
    growth_stress_loss_inr = corpus * (growth_pct / 100.0) * (stress_dd / 100.0)
    req_gain_pct = (1.0 / (1.0 - stress_dd / 100.0) - 1.0) * 100.0
    yrs_recovery = np.log(1.0 + req_gain_pct / 100.0) / np.log(1.0 + recovery_cagr / 100.0)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            f'<div class="card"><div class="label">Weighted Pre-Tax Return</div><div class="val">{weighted_ret_pct:.2f}%</div></div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f'<div class="card"><div class="label">Growth Sleeve</div><div class="val">{growth_pct:.1f}%</div></div>',
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f'<div class="card"><div class="label">Defensive + Gold</div><div class="val">{defensive_pct:.1f}%</div></div>',
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            f'<div class="card"><div class="label">Growth Stress Loss</div><div class="val">₹{growth_stress_loss_inr:,.0f}</div></div>',
            unsafe_allow_html=True,
        )

    if abs(alloc_sum_pct - 100.0) > 1.0:
        st.warning(f"`{selected_name}` sums to {alloc_sum_pct:.1f}% (weights normalized to 100% for diagnostics).")

    left, right = st.columns([1.25, 1])
    with left:
        st.markdown("#### Allocation (%) vs. Pre-Tax Return (%)")
        fig_bar = go.Figure()
        fig_bar.add_trace(
            go.Bar(
                name="Allocation %",
                x=df["Instrument"],
                y=df["Weight"] * 100.0,
                marker_color="#FF6600",
            )
        )
        fig_bar.add_trace(
            go.Bar(
                name="Pre-Tax Return %",
                x=df["Instrument"],
                y=df["Pre_Tax_Return"] * 100.0,
                marker_color="#777777",
            )
        )
        fig_bar.update_layout(
            barmode="group",
            template="plotly_dark",
            paper_bgcolor="#121212",
            plot_bgcolor="#121212",
            height=350,
            yaxis_title="Percent (%)",
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with right:
        st.markdown("#### Bucket Mix")
        b_df = df.groupby("Bucket", as_index=False)["Weight"].sum()
        fig_pie = go.Figure(
            data=[
                go.Pie(
                    labels=b_df["Bucket"],
                    values=b_df["Weight"] * 100.0,
                    hole=0.55,
                )
            ]
        )
        fig_pie.update_layout(
            template="plotly_dark",
            paper_bgcolor="#121212",
            height=350,
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    display_df = pd.DataFrame(
        {
            "Instrument": df["Instrument"],
            "Bucket": df["Bucket"],
            "Allocation (%)": (df["Weight"] * 100.0).round(2),
            "Pre-Tax Return (%)": (df["Pre_Tax_Return"] * 100.0).round(2),
            "Weighted Contribution (%)": (df["Weight"] * df["Pre_Tax_Return"] * 100.0).round(2),
        }
    )
    st.markdown("#### Allocation & Return Breakdown")
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.caption(
        f"Source: `{source_lbl}` • Growth-sleeve drawdown recovery reference at {stress_dd}% stress / {recovery_cagr}% p.a.: ~{yrs_recovery:.1f} yrs."
    )
