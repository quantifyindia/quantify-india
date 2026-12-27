
import streamlit as st


def render_mf_distribution() -> None:
    st.subheader("1. Mutual Fund Distribution (ARN-243977)")
    st.markdown(
        """
        Quantify India operates as an AMFI-registered Mutual Fund Distributor (**ARN-243977**),
        helping investors structure core asset allocation across equity, hybrid, and debt sleeves
        without ad-hoc fund overlapping.
        """
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            """
            <div class="card">
                <div class="label">Core Role</div>
                <div style="font-size:16px;font-weight:600;margin-top:6px;">Allocation Architecture</div>
                <div style="color:#CCCCCC;font-size:14px;margin-top:6px;">
                    Mapping goals, liquidity windows, and tax buckets into disciplined regular-plan execution.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="card">
                <div class="label">Diagnostic Focus</div>
                <div style="font-size:16px;font-weight:600;margin-top:6px;">Overlap &amp; Drawdown Control</div>
                <div style="color:#CCCCCC;font-size:14px;margin-top:6px;">
                    Spotting closet-indexing, redundant category bets, and sequence-of-returns exposure.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            """
            <div class="card">
                <div class="label">Governance</div>
                <div style="font-size:16px;font-weight:600;margin-top:6px;">Process Over Forecasts</div>
                <div style="color:#CCCCCC;font-size:14px;margin-top:6px;">
                    Periodic rebalancing reviews anchored to risk budgets rather than market headlines.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
