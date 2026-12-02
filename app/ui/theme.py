"""
FitVision AI - Dark theme styling for Streamlit.
"""

THEME_CSS = """
<style>
:root {
    --fv-bg: #0e1117;
    --fv-card: #161b22;
    --fv-accent-blue: #3b82f6;
    --fv-accent-green: #22c55e;
    --fv-accent-yellow: #eab308;
    --fv-accent-red: #ef4444;
    --fv-text-muted: #9ca3af;
}

.stApp {
    background-color: var(--fv-bg);
}

.fv-card {
    background: var(--fv-card);
    border: 1px solid #2a2f3a;
    border-radius: 16px;
    padding: 20px 24px;
    margin-bottom: 16px;
}

.fv-stat-value {
    font-size: 2rem;
    font-weight: 700;
    color: white;
}

.fv-stat-label {
    color: var(--fv-text-muted);
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

.fv-badge {
    display: inline-block;
    background: linear-gradient(135deg, var(--fv-accent-blue), var(--fv-accent-green));
    color: white;
    padding: 6px 14px;
    border-radius: 999px;
    font-size: 0.85rem;
    font-weight: 600;
    margin: 4px;
}

.fv-hero-title {
    font-size: 3rem;
    font-weight: 800;
    background: linear-gradient(135deg, #3b82f6, #22c55e);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0;
}

.fv-hero-tagline {
    color: var(--fv-text-muted);
    font-size: 1.2rem;
    margin-top: 4px;
}

.fv-feedback-green { color: var(--fv-accent-green); font-weight: 700; font-size: 1.3rem; }
.fv-feedback-yellow { color: var(--fv-accent-yellow); font-weight: 700; font-size: 1.3rem; }
.fv-feedback-red { color: var(--fv-accent-red); font-weight: 700; font-size: 1.3rem; }

.fv-rep-counter {
    font-size: 3rem;
    font-weight: 800;
    color: white;
    text-align: center;
}

.fv-disclaimer {
    color: var(--fv-text-muted);
    font-size: 0.75rem;
    border-top: 1px solid #2a2f3a;
    padding-top: 12px;
    margin-top: 24px;
}
</style>
"""


def inject_theme(st):
    st.markdown(THEME_CSS, unsafe_allow_html=True)
