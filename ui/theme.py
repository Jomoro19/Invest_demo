"""
QuantVision — Dark Fintech Theme
===================================
Injects premium dark-mode CSS into the Streamlit app with glassmorphism,
animations, and polished fintech aesthetics.
"""

import streamlit as st

# ── CSS Theme ───────────────────────────────────────────────────────
THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* Global */
html, body, [class*="st-"] {
    font-family: 'Inter', sans-serif;
}
.stApp {
    background: linear-gradient(180deg, #0e1117 0%, #131722 100%);
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #0e1117;
    border-right: 1px solid rgba(255,255,255,0.06);
}
section[data-testid="stSidebar"] .stRadio label {
    color: #e0e0e0 !important;
}

/* Headers */
h1 {
    color: #e0e0e0;
    font-weight: 700;
    letter-spacing: -0.5px;
    background: linear-gradient(135deg, #4fc3f7 0%, #b388ff 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}
h2 { color: #b0bec5; font-weight: 600; }
h3 { color: #90a4ae; font-weight: 500; }

/* Metric cards — glassmorphism */
div[data-testid="stMetric"] {
    background: linear-gradient(135deg, rgba(30,34,53,0.8) 0%, rgba(35,41,64,0.8) 100%);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 14px;
    padding: 16px 20px;
    box-shadow: 0 8px 32px rgba(0,0,0,0.3), inset 0 1px 0 rgba(255,255,255,0.05);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}
div[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 12px 40px rgba(0,0,0,0.4), inset 0 1px 0 rgba(255,255,255,0.08);
}
div[data-testid="stMetric"] label {
    color: #9e9e9e !important;
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}
div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: #e0e0e0 !important;
    font-weight: 600;
}

/* Tabs */
button[data-baseweb="tab"] {
    color: #9e9e9e !important;
    font-weight: 500;
    transition: color 0.2s ease;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #4fc3f7 !important;
    border-bottom-color: #4fc3f7 !important;
}

/* DataFrames */
div[data-testid="stDataFrame"] {
    border: 1px solid rgba(255,255,255,0.06);
    border-radius: 8px;
}

/* Expanders */
details {
    background: rgba(26,30,46,0.7);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    border: 1px solid rgba(255,255,255,0.06);
    border-radius: 10px;
    transition: border-color 0.2s ease;
}
details:hover {
    border-color: rgba(79,195,247,0.2);
}

/* Buttons */
button[kind="primary"] {
    background: linear-gradient(135deg, #4fc3f7 0%, #b388ff 100%) !important;
    color: #0e1117 !important;
    font-weight: 600;
    border: none;
    border-radius: 8px;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
button[kind="primary"]:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 16px rgba(79,195,247,0.3);
}

/* Card utility */
.qv-card {
    background: linear-gradient(135deg, rgba(30,34,53,0.8) 0%, rgba(35,41,64,0.8) 100%);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(255,255,255,0.06);
    border-radius: 14px;
    padding: 20px;
    margin-bottom: 16px;
    box-shadow: 0 8px 32px rgba(0,0,0,0.25), inset 0 1px 0 rgba(255,255,255,0.05);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.qv-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 12px 40px rgba(0,0,0,0.35);
}

/* Glassmorphism card */
.qv-glass {
    background: rgba(30,34,53,0.4);
    backdrop-filter: blur(20px);
    -webkit-backdrop-filter: blur(20px);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 16px;
    padding: 24px;
    margin-bottom: 16px;
    box-shadow: 0 8px 32px rgba(0,0,0,0.3);
}

/* Signal badge */
.signal-badge {
    display: inline-block;
    padding: 6px 18px;
    border-radius: 20px;
    font-weight: 600;
    font-size: 0.95rem;
    letter-spacing: 0.3px;
    transition: transform 0.2s ease;
}
.signal-badge:hover {
    transform: scale(1.05);
}
.signal-strong-buy {
    background: rgba(0,230,118,0.2);
    color: #00e676;
    border: 1px solid #00e676;
    animation: pulse-green 2s ease-in-out infinite;
}
.signal-buy { background: rgba(0,230,118,0.1); color: #69f0ae; border: 1px solid #69f0ae; }
.signal-neutral { background: rgba(255,215,64,0.1); color: #ffd740; border: 1px solid #ffd740; }
.signal-sell { background: rgba(255,82,82,0.1); color: #ff8a80; border: 1px solid #ff8a80; }
.signal-strong-sell {
    background: rgba(255,82,82,0.2);
    color: #ff5252;
    border: 1px solid #ff5252;
    animation: pulse-red 2s ease-in-out infinite;
}

/* Pulse animation for strong signals */
@keyframes pulse-green {
    0%, 100% { box-shadow: 0 0 0 0 rgba(0,230,118,0.3); }
    50% { box-shadow: 0 0 12px 4px rgba(0,230,118,0.15); }
}
@keyframes pulse-red {
    0%, 100% { box-shadow: 0 0 0 0 rgba(255,82,82,0.3); }
    50% { box-shadow: 0 0 12px 4px rgba(255,82,82,0.15); }
}

/* Confidence gauge */
.confidence-bar {
    height: 8px;
    border-radius: 4px;
    background: #2a2e3e;
    overflow: hidden;
    margin-top: 4px;
}
.confidence-fill {
    height: 100%;
    border-radius: 4px;
    transition: width 0.8s cubic-bezier(0.4, 0, 0.2, 1);
}

/* Section accent divider */
.qv-accent-divider {
    height: 3px;
    background: linear-gradient(90deg, #4fc3f7, #b388ff, #4fc3f7);
    border-radius: 2px;
    margin: 24px 0;
    background-size: 200% 100%;
    animation: shimmer 3s ease-in-out infinite;
}
@keyframes shimmer {
    0% { background-position: 200% 0; }
    100% { background-position: -200% 0; }
}

/* Download buttons */
div[data-testid="stDownloadButton"] > button {
    background: linear-gradient(135deg, rgba(30,34,53,0.8) 0%, rgba(35,41,64,0.8) 100%) !important;
    border: 1px solid rgba(79,195,247,0.3) !important;
    color: #4fc3f7 !important;
    font-weight: 500;
    border-radius: 8px;
    transition: all 0.2s ease;
}
div[data-testid="stDownloadButton"] > button:hover {
    background: linear-gradient(135deg, rgba(79,195,247,0.15) 0%, rgba(179,136,255,0.15) 100%) !important;
    transform: translateY(-1px);
}

/* Footer */
.qv-disclaimer {
    color: #616161;
    font-size: 0.75rem;
    border-top: 1px solid rgba(255,255,255,0.06);
    padding-top: 12px;
    margin-top: 24px;
}

/* Scrollbar */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #0e1117; }
::-webkit-scrollbar-thumb { background: #2a2e3e; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #3a3e4e; }

/* Responsive adjustments */
@media (max-width: 768px) {
    div[data-testid="stMetric"] {
        padding: 12px 14px;
        border-radius: 10px;
    }
    .signal-badge { font-size: 0.85rem; padding: 5px 14px; }
    h1 { font-size: 1.6rem; }
}
</style>
"""


def inject_theme():
    """Call once at the top of app.py to inject the theme."""
    st.markdown(THEME_CSS, unsafe_allow_html=True)


def signal_badge(signal: str) -> str:
    """Return HTML for a styled signal badge."""
    css_class = signal.lower().replace(" ", "-")
    return f'<span class="signal-badge signal-{css_class}">{signal}</span>'


def confidence_bar(value: float, color: str = "#4fc3f7") -> str:
    """Return HTML for a confidence meter bar."""
    return (
        f'<div class="confidence-bar">'
        f'<div class="confidence-fill" style="width:{value}%;background:{color};"></div>'
        f'</div>'
    )


def accent_divider() -> str:
    """Return HTML for an animated gradient divider."""
    return '<div class="qv-accent-divider"></div>'


def metric_card(label: str, value: str, delta: str = "", color: str = "#e0e0e0") -> str:
    """Custom metric card HTML with glassmorphism."""
    delta_html = f'<div style="color:{color};font-size:0.85rem;">{delta}</div>' if delta else ""
    return (
        f'<div class="qv-glass">'
        f'<div style="color:#9e9e9e;font-size:0.75rem;text-transform:uppercase;">{label}</div>'
        f'<div style="color:{color};font-size:1.5rem;font-weight:700;margin-top:4px;">{value}</div>'
        f'{delta_html}'
        f'</div>'
    )
