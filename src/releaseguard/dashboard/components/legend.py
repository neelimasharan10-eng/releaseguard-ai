import streamlit as st

from releaseguard.dashboard.components.styles import inject_badge_styles


def render_legend() -> None:
    inject_badge_styles()
    st.markdown(
        "**Facts vs inferences:** "
        '<span class="rg-badge-confirmed">Confirmed</span> '
        "— rule findings with evidence references; "
        '<span class="rg-badge-inference">AI inference</span> '
        "— narrative or insights from LLM fields (`llm_insights`).",
        unsafe_allow_html=True,
    )