"""Badge styling for facts vs AI inference."""

import streamlit as st

from releaseguard.dashboard.analysis.labels import FactInferenceLabel

_BADGE_CSS = """
<style>
.rg-badge-confirmed {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 6px;
  background: #0d6e3a22;
  color: #0d6e3a;
  font-size: 0.85rem;
  font-weight: 600;
}
.rg-badge-inference {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 6px;
  background: #8a5a0022;
  color: #8a5a00;
  font-size: 0.85rem;
  font-weight: 600;
}
</style>
"""


def inject_badge_styles() -> None:
    st.markdown(_BADGE_CSS, unsafe_allow_html=True)


def badge_html(label: FactInferenceLabel) -> str:
    if label == FactInferenceLabel.CONFIRMED:
        return '<span class="rg-badge-confirmed">Confirmed</span>'
    return '<span class="rg-badge-inference">AI inference</span>'