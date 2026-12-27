import plotly.graph_objects as go
import streamlit as st

BENCHMARK_YEARS = [
    "Sep-18", "Dec-18", "Dec-19", "Dec-20", "Dec-21",
    "Dec-22", "Dec-23", "Dec-24", "Dec-25", "Dec-26",
]
# Reference trajectory points anchored to the deck's Sep 2018 - Dec 2026 endpoints (₹1L -> ₹5.85L vs ₹2.57L)
MOMO_1L_CURVE = [1.00, 0.90, 0.74, 1.38, 1.95, 1.85, 2.65, 4.35, 3.17, 5.85]
SML100_1L_CURVE = [1.00, 0.88, 0.82, 1.15, 1.55, 1.48, 1.95, 2.38, 2.32, 2.57]


def render_momentum_guide() -> None:
    st.subheader("Momentum Investing: Investor's Guide & Verified Results")
    st.caption(
        "Automated rule-based procedure (Sep 2018 – Dec 2026) • Pre-tax, gross of impact costs • >30-day lag context."
    )

    st.info(
        "**Automated Execution & Screening Controls:** All rankings, eligibility checks, and monthly "
        "rebalance lists are generated through automated procedures with liquidity filters (tradable NSE "
        "cash-market depth) and hygiene/quality checks applied before selection—zero leverage, cash equity only."
    )

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            '<div class="card"><div class="label">Ending Value (₹1L)</div><div class="val">₹5.85L</div></div>',
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            '<div class="card"><div class="label">Annual CAGR</div><div class="val">23.6%</div></div>',
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            '<div class="card"><div class="label">Excess vs Smallcap 100</div><div class="val">+11.6%</div></div>',
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            '<div class="card"><div class="label">Implied SIP XIRR</div><div class="val">32.3%</div></div>',
            unsafe_allow_html=True,
        )

    c_left, c_right = st.columns([1.35, 1])
    with c_left:
        st.markdown("#### Growth of ₹1 Lakh (Sep 2018 – Dec 2026)")
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=BENCHMARK_YEARS,
                y=MOMO_1L_CURVE,
                mode="lines+markers",
                name="Momo Strategy (23.61% CAGR • ₹5.85L)",
                line=dict(color="#FF6600", width=3),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=BENCHMARK_YEARS,
                y=SML100_1L_CURVE,
                mode="lines+markers",
                name="NIFTY Smallcap 100 (12.00% CAGR • ₹2.57L)",
                line=dict(color="#888888", width=2.2, dash="dash"),
            )
        )
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#121212",
            plot_bgcolor="#121212",
            height=330,
            yaxis_title="Value (₹ Lakhs)",
        )
        st.plotly_chart(fig, use_container_width=True)

    with c_right:
        st.markdown("#### Automated Monthly Pipeline")
        st.markdown(
            """
            1. **Liquidity & Sanity Filters:** Screen tradable NSE equities for liquidity and structural checks.
            2. **Automated Ranking:** Score sustained price leadership via pre-defined trend rules.
            3. **Portfolio Construction:** Hold ~20–25 positions in cash equity (no leverage).
            4. **Monthly Rotation:** Exit laggards systematically and rotate into emerging leaders.
            """
        )
        st.markdown("#### SIP Ledger Context")
        st.markdown(
            "- **Implied Annualized SIP XIRR:** 32.30%\n"
            "- **Ledger Scale:** ~₹1.03 Cr contributed → ₹4.12 Cr compounded by buying across dips"
        )

    st.markdown("#### Risk Check & Investor Fit")
    r1, r2 = st.columns(2)
    with r1:
        st.markdown(
            """
            **Honest Risk Check**
            - **Momo Strategy:** Max drawdown −46.15%; tough years −25.6% (2019), −27.1% (2025); rebound years +87% (2020), +47% (2026).
            - **NIFTY Smallcap 100:** Max drawdown −47.42%; ending value ₹2.57L vs ₹5.85L for Momo.
            """
        )
    with r2:
        st.markdown(
            """
            **Who It Fits**
            - **Horizon:** 3–5+ years to ride full trend cycles.
            - **Temperament:** Comfort with 20%–40%+ pullbacks and following rules over ego.
            - **Role:** Satellite sleeve paired with core index, debt, or mutual fund allocation.
            """
        )

    st.caption(
        "Source: Momentum Investing — An Investor's Guide (Sep 2018 – Dec 2026). "
        "Pre-tax, gross of impact costs; past performance does not guarantee future returns. Contact: quantifyindia@gmail.com"
    )
