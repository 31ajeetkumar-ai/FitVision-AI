"""
FitVision AI - Reusable UI components (stat cards, badges, disclaimer).
"""
from app.config import SAFETY_DISCLAIMER


def stat_card(st, label, value, col=None):
    target = col if col is not None else st
    target.markdown(
        f"""<div class="fv-card">
            <div class="fv-stat-value">{value}</div>
            <div class="fv-stat-label">{label}</div>
        </div>""",
        unsafe_allow_html=True,
    )


def badge(st, text):
    st.markdown(f'<span class="fv-badge">{text}</span>', unsafe_allow_html=True)


def safety_disclaimer(st):
    st.markdown(f'<div class="fv-disclaimer">⚠️ {SAFETY_DISCLAIMER}</div>', unsafe_allow_html=True)


def feedback_banner(st, message, color):
    css_class = {"green": "fv-feedback-green", "yellow": "fv-feedback-yellow", "red": "fv-feedback-red"}.get(color, "fv-feedback-green")
    icon = {"green": "🟢", "yellow": "🟡", "red": "🔴"}.get(color, "🟢")
    st.markdown(f'<div class="{css_class}">{icon} {message}</div>', unsafe_allow_html=True)
