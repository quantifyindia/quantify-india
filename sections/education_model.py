
import streamlit as st


def render_education_model() -> None:
    st.subheader("3. Education Model (Guided Implementation)")
    st.markdown(
        """
        Hands-on educational cohorts and walkthroughs designed for individuals who want to understand
        **asset allocation mechanics** and **rules-based stock selection**—without outsourcing their
        judgment to tips or black-box promises.
        """
    )

    left, right = st.columns(2)
    with left:
        st.markdown("**What Participants Learn**")
        st.markdown(
            """
            - Structuring core vs. satellite buckets and sizing positions for drawdowns
            - Reading trend filters, ranking logic, liquidity checks, and rebalance rules
            - Logging turnover, slippage, and behavioral errors in a repeatable journal
            """
        )
    with right:
        st.markdown("**How Hand-Holding Works**")
        st.markdown(
            """
            - Structured diagnostic reviews using anonymized or sample portfolios
            - Clear separation between MF distribution (**ARN-243977**) and skill-building
            - Contact for schedules &amp; syllabus: `quantifyindia@gmail.com`
            """
        )
