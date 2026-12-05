"""Certivva Enterprise Design System (CEDS) tokens, CSS, and Plotly styling."""

from typing import Any, Dict, Optional

CERTIVA_LOGO_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" fill="none" width="34" height="34">
  <path d="M60 14 C78 22 96 23 100 24 C100 60 84 88 60 106 C36 88 20 60 20 24 C24 23 42 22 60 14 Z"
        stroke="currentColor" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round" fill="none" />
  <path d="M66 48 C60 42 48 42 42 50 C35 60 37 74 48 80 C58 84 70 78 76 68 L92 38"
        stroke="var(--cv-primary, #0056D2)" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" fill="none" />
  <circle cx="92" cy="38" r="5" fill="var(--cv-success, #16834A)" />
</svg>
""".strip()

THEME_PALETTES: Dict[str, Dict[str, Any]] = {
    "light": {
        "color_scheme": "light",
        "bg": "#FFFFFF",
        "bg_page": "#F2F5FA",
        "surface": "#FFFFFF",
        "surface_alt": "#F4F7FB",
        "surface_hover": "#EBF1F8",
        "primary": "#0056D2",
        "primary_hover": "#0046AD",
        "primary_subtle": "#DCEAFF",
        "primary_soft": "#EFF6FF",
        "primary_border": "#93C5FD",
        "text_primary": "#0B1220",
        "text_secondary": "#1E293B",
        "text_muted": "#475569",
        "border": "#CBD5E1",
        "border_strong": "#94A3B8",
        "divider": "#E2E8F0",
        "shadow_sm": "0 1px 3px rgba(15, 23, 42, 0.06)",
        "shadow_md": "0 8px 24px rgba(0, 86, 210, 0.10)",
        "tag_bg": "#E8EEF5",
        "tag_text": "#1E293B",
        "success": "#16834A",
        "success_soft": "#ECFDF5",
        "success_border": "#86EFAC",
        "warning": "#92400E",
        "warning_soft": "#FEF3C7",
        "warning_border": "#FCD34D",
        "danger": "#B91C1C",
        "danger_soft": "#FEF2F2",
        "danger_border": "#FCA5A5",
        "info": "#0369A1",
        "info_soft": "#E0F2FE",
        "info_border": "#7DD3FC",
        "logo_stroke": "#10213B",
        "plotly_template": "plotly_white",
        "plotly_plot_bg": "#FFFFFF",
        "plotly_font": "#0B1220",
        "plotly_grid": "#E2E8F0",
        "plotly_colors": ["#0056D2", "#0284C7", "#16834A", "#4338CA", "#0D9488", "#B7791F", "#C62828"],
    },
    "dark": {
        "color_scheme": "dark",
        "bg": "#0B1120",
        "bg_page": "#0B1120",
        "surface": "#111827",
        "surface_alt": "#162033",
        "surface_hover": "#1E293B",
        "primary": "#3B82F6",
        "primary_hover": "#60A5FA",
        "primary_subtle": "rgba(59, 130, 246, 0.24)",
        "primary_soft": "rgba(37, 99, 235, 0.28)",
        "primary_border": "rgba(147, 197, 253, 0.55)",
        "text_primary": "#F8FAFC",
        "text_secondary": "#E2E8F0",
        "text_muted": "#CBD5E1",
        "border": "#334155",
        "border_strong": "#475569",
        "divider": "#1E293B",
        "shadow_sm": "0 2px 8px rgba(0, 0, 0, 0.35)",
        "shadow_md": "0 12px 28px rgba(0, 0, 0, 0.45)",
        "tag_bg": "#1E293B",
        "tag_text": "#F1F5F9",
        "success": "#4ADE80",
        "success_soft": "rgba(22, 131, 74, 0.24)",
        "success_border": "rgba(74, 222, 128, 0.45)",
        "warning": "#FCD34D",
        "warning_soft": "rgba(183, 121, 31, 0.24)",
        "warning_border": "rgba(252, 211, 77, 0.45)",
        "danger": "#FCA5A5",
        "danger_soft": "rgba(198, 40, 40, 0.24)",
        "danger_border": "rgba(252, 165, 165, 0.45)",
        "info": "#7DD3FC",
        "info_soft": "rgba(2, 132, 199, 0.24)",
        "info_border": "rgba(125, 211, 252, 0.45)",
        "logo_stroke": "#F8FAFC",
        "plotly_template": "plotly_dark",
        "plotly_plot_bg": "#111827",
        "plotly_font": "#F8FAFC",
        "plotly_grid": "#1E293B",
        "plotly_colors": ["#3B82F6", "#38BDF8", "#34D399", "#818CF8", "#2DD4BF", "#FBBF24", "#F87171"],
    },
}


def get_palette(theme_mode: str = "light") -> Dict[str, Any]:
    """Return the active Certivva palette dictionary."""
    return THEME_PALETTES.get(theme_mode, THEME_PALETTES["light"])


def build_certiva_css(theme_mode: str = "light") -> str:
    """Build complete Certivva Enterprise Design System CSS for Streamlit."""
    p = get_palette(theme_mode)
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;500;600;700;800&family=Inter:wght@400;500;600;700;800&family=Manrope:wght@600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {{
  color-scheme: {p['color_scheme']};
  --text-color: {p['text_primary']};
  --background-color: {p['bg']};
  --secondary-background-color: {p['surface_alt']};
  --primary-color: {p['primary']};
  --cv-bg: {p['bg']};
  --cv-bg-page: {p['bg_page']};
  --cv-surface: {p['surface']};
  --cv-surface-alt: {p['surface_alt']};
  --cv-surface-hover: {p['surface_hover']};
  --cv-primary: {p['primary']};
  --cv-primary-hover: {p['primary_hover']};
  --cv-primary-subtle: {p['primary_subtle']};
  --cv-primary-soft: {p['primary_soft']};
  --cv-primary-border: {p['primary_border']};
  --cv-text-primary: {p['text_primary']};
  --cv-text-secondary: {p['text_secondary']};
  --cv-text-muted: {p['text_muted']};
  --cv-border: {p['border']};
  --cv-border-strong: {p['border_strong']};
  --cv-divider: {p['divider']};
  --cv-shadow-sm: {p['shadow_sm']};
  --cv-shadow-md: {p['shadow_md']};
  --cv-tag-bg: {p['tag_bg']};
  --cv-tag-text: {p['tag_text']};
  --cv-success: {p['success']};
  --cv-success-soft: {p['success_soft']};
  --cv-success-border: {p['success_border']};
  --cv-warning: {p['warning']};
  --cv-warning-soft: {p['warning_soft']};
  --cv-warning-border: {p['warning_border']};
  --cv-danger: {p['danger']};
  --cv-danger-soft: {p['danger_soft']};
  --cv-danger-border: {p['danger_border']};
  --cv-info: {p['info']};
  --cv-info-soft: {p['info_soft']};
  --cv-info-border: {p['info_border']};
  --cv-font-body: "Source Sans 3", "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  --cv-font-heading: "Manrope", "Source Sans 3", "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --cv-font-mono: "JetBrains Mono", SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}}

/* Global App Canvas */
html, body, .stApp {{
  color-scheme: {p['color_scheme']};
  font-family: var(--cv-font-body) !important;
  background-color: var(--cv-bg) !important;
  color: var(--cv-text-primary) !important;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}}

header[data-testid="stHeader"] {{
  background-color: var(--cv-surface) !important;
  border-bottom: 1px solid var(--cv-border) !important;
  color: var(--cv-text-primary) !important;
}}

header[data-testid="stHeader"] *,
div[data-testid="stToolbar"] *,
div[data-testid="stDecoration"] {{
  color: var(--cv-text-primary) !important;
}}

.block-container,
div[data-testid="stMainBlockContainer"] {{
  padding-top: 5rem !important;
  padding-bottom: 3rem !important;
  max-width: 1320px !important;
}}

/* Typography */
h1, h2, h3, h4, h5, h6,
[data-testid="stMarkdownContainer"] h1,
[data-testid="stMarkdownContainer"] h2,
[data-testid="stMarkdownContainer"] h3,
[data-testid="stMarkdownContainer"] h4 {{
  font-family: var(--cv-font-heading) !important;
  color: var(--cv-text-primary) !important;
  letter-spacing: -0.02em;
  font-weight: 800;
}}

[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li {{
  color: var(--cv-text-secondary);
  font-size: 15.5px;
  line-height: 1.6;
}}

[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {{
  color: var(--cv-text-muted) !important;
  font-size: 13px !important;
  opacity: 1 !important;
}}

code, pre, kbd, samp {{
  font-family: var(--cv-font-mono) !important;
}}

[data-testid="stMarkdownContainer"] code {{
  background: var(--cv-primary-soft);
  color: var(--cv-primary);
  border: 1px solid var(--cv-primary-border);
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 0.88em;
}}

/* Widget Labels, Radios, Toggles, Sliders */
div[data-testid="stWidgetLabel"],
div[data-testid="stWidgetLabel"] label,
div[data-testid="stWidgetLabel"] p,
div[data-testid="stCheckbox"] label,
div[data-testid="stCheckbox"] label p,
div[data-testid="stRadio"] label,
div[data-testid="stRadio"] label p,
div[data-testid="stSlider"] label,
div[data-testid="stSlider"] p,
div[data-testid="stSlider"] span {{
  color: var(--cv-text-primary) !important;
  font-weight: 600 !important;
  opacity: 1 !important;
}}

/* Sidebar (Certivva Navigation Shell) */
section[data-testid="stSidebar"] {{
  background-color: var(--cv-surface) !important;
  border-right: 1px solid var(--cv-border) !important;
  box-shadow: var(--cv-shadow-sm);
  color: var(--cv-text-primary) !important;
}}

section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{
  color: var(--cv-text-primary) !important;
}}

section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{
  color: var(--cv-text-muted) !important;
}}

section[data-testid="stSidebar"] div[role="radiogroup"] {{
  gap: 4px;
}}

section[data-testid="stSidebar"] div[role="radiogroup"] > label {{
  border-radius: 8px;
  padding: 8px 12px !important;
  border: 1px solid transparent;
  transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease;
  margin-bottom: 2px;
  position: relative;
}}

section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {{
  background-color: var(--cv-surface-alt) !important;
  border-color: var(--cv-border);
}}

section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {{
  background-color: var(--cv-primary-soft) !important;
  border-color: var(--cv-primary-border) !important;
  box-shadow: inset 4px 0 0 var(--cv-primary);
}}

section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p {{
  color: var(--cv-primary) !important;
  font-weight: 700 !important;
}}

/* Buttons (Certivva CEDS — force inner <p> contrast so markdown styles never leak) */
div.stButton > button,
div.stDownloadButton > button,
div[data-testid="stFormSubmitButton"] > button {{
  border-radius: 6px !important;
  font-family: var(--cv-font-body) !important;
  font-weight: 600 !important;
  font-size: 14px !important;
  padding: 0.55rem 1.15rem !important;
  transition: background-color 0.15s ease, border-color 0.15s ease, transform 0.15s ease, box-shadow 0.15s ease !important;
}}

div.stButton > button[kind="primary"],
div.stButton > button[data-testid="stBaseButton-primary"],
div[data-testid="stFormSubmitButton"] > button[kind="primary"],
div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primary"] {{
  background: linear-gradient(135deg, #0056D2 0%, #0046AD 100%) !important;
  border: 1px solid #0046AD !important;
  color: #FFFFFF !important;
  box-shadow: 0 3px 10px rgba(0, 86, 210, 0.24) !important;
}}

div.stButton > button[kind="primary"] *,
div.stButton > button[data-testid="stBaseButton-primary"] *,
div[data-testid="stFormSubmitButton"] > button[kind="primary"] *,
div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primary"] * {{
  color: #FFFFFF !important;
}}

div.stButton > button[kind="primary"]:hover,
div.stButton > button[data-testid="stBaseButton-primary"]:hover,
div[data-testid="stFormSubmitButton"] > button[kind="primary"]:hover,
div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primary"]:hover {{
  background: linear-gradient(135deg, #0046AD 0%, #003585 100%) !important;
  border-color: #003585 !important;
  color: #FFFFFF !important;
  box-shadow: 0 6px 16px rgba(0, 86, 210, 0.32) !important;
  transform: translateY(-1px);
}}

div.stButton > button[kind="secondary"],
div.stButton > button[data-testid="stBaseButton-secondary"],
div.stDownloadButton > button,
div[data-testid="stFormSubmitButton"] > button[kind="secondary"],
div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-secondary"] {{
  background-color: var(--cv-surface) !important;
  border: 1px solid var(--cv-border-strong) !important;
  color: var(--cv-text-primary) !important;
  box-shadow: var(--cv-shadow-sm) !important;
}}

div.stButton > button[kind="secondary"] *,
div.stButton > button[data-testid="stBaseButton-secondary"] *,
div.stDownloadButton > button *,
div[data-testid="stFormSubmitButton"] > button[kind="secondary"] *,
div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-secondary"] * {{
  color: var(--cv-text-primary) !important;
}}

div.stButton > button[kind="secondary"]:hover,
div.stButton > button[data-testid="stBaseButton-secondary"]:hover,
div.stDownloadButton > button:hover,
div[data-testid="stFormSubmitButton"] > button[kind="secondary"]:hover,
div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-secondary"]:hover {{
  background-color: var(--cv-surface-alt) !important;
  border-color: var(--cv-primary) !important;
  color: var(--cv-primary) !important;
}}

div.stButton > button[kind="secondary"]:hover *,
div.stButton > button[data-testid="stBaseButton-secondary"]:hover *,
div.stDownloadButton > button:hover *,
div[data-testid="stFormSubmitButton"] > button[kind="secondary"]:hover *,
div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-secondary"]:hover * {{
  color: var(--cv-primary) !important;
}}

/* Metrics (Certivva Card Enterprise Top-Border Style) */
div[data-testid="stMetric"] {{
  background-color: var(--cv-surface) !important;
  border: 1px solid var(--cv-border) !important;
  border-top: 3px solid var(--cv-primary) !important;
  border-radius: 10px !important;
  padding: 16px 18px !important;
  box-shadow: var(--cv-shadow-sm) !important;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}}

div[data-testid="stMetric"]:hover {{
  border-color: var(--cv-border-strong) !important;
  border-top-color: var(--cv-primary) !important;
  box-shadow: var(--cv-shadow-md) !important;
}}

div[data-testid="stMetricLabel"] p,
div[data-testid="stMetricLabel"] label {{
  font-size: 11.5px !important;
  font-weight: 700 !important;
  text-transform: uppercase !important;
  letter-spacing: 0.06em !important;
  color: var(--cv-text-muted) !important;
}}

div[data-testid="stMetricValue"],
div[data-testid="stMetricValue"] * {{
  font-family: var(--cv-font-heading) !important;
  font-weight: 800 !important;
  color: var(--cv-text-primary) !important;
}}

/* Tabs */
div[data-baseweb="tab-list"] {{
  border-bottom: 1px solid var(--cv-border) !important;
  gap: 8px;
}}

button[data-baseweb="tab"],
button[data-baseweb="tab"] * {{
  font-family: var(--cv-font-body) !important;
  font-weight: 600 !important;
  font-size: 14px !important;
  color: var(--cv-text-secondary) !important;
}}

button[data-baseweb="tab"] {{
  padding: 10px 16px !important;
  border-radius: 6px 6px 0 0 !important;
}}

button[data-baseweb="tab"][aria-selected="true"] {{
  background-color: var(--cv-primary-soft) !important;
}}

button[data-baseweb="tab"][aria-selected="true"],
button[data-baseweb="tab"][aria-selected="true"] * {{
  color: var(--cv-primary) !important;
  font-weight: 700 !important;
}}

div[data-baseweb="tab-highlight"] {{
  background-color: var(--cv-primary) !important;
  height: 3px !important;
}}

/* Inputs, Textareas, Selectboxes, Dropdown Popovers */
div[data-baseweb="input"] > div,
div[data-baseweb="textarea"] > div,
div[data-baseweb="select"] > div {{
  background-color: var(--cv-surface) !important;
  border: 1px solid var(--cv-border-strong) !important;
  border-radius: 6px !important;
  color: var(--cv-text-primary) !important;
}}

div[data-baseweb="input"] input,
div[data-baseweb="textarea"] textarea,
div[data-baseweb="select"] *,
div[data-testid="stChatInput"] textarea {{
  color: var(--cv-text-primary) !important;
  -webkit-text-fill-color: var(--cv-text-primary) !important;
}}

div[data-baseweb="input"] input::placeholder,
div[data-baseweb="textarea"] textarea::placeholder,
div[data-testid="stChatInput"] textarea::placeholder {{
  color: var(--cv-text-muted) !important;
  -webkit-text-fill-color: var(--cv-text-muted) !important;
  opacity: 1 !important;
}}

div[data-baseweb="input"]:focus-within > div,
div[data-baseweb="textarea"]:focus-within > div,
div[data-baseweb="select"]:focus-within > div {{
  border-color: var(--cv-primary) !important;
  box-shadow: 0 0 0 3px var(--cv-primary-subtle) !important;
}}

div[data-baseweb="popover"],
div[data-baseweb="popover"] > div,
ul[data-baseweb="menu"],
div[role="listbox"] {{
  background-color: var(--cv-surface) !important;
  border: 1px solid var(--cv-border-strong) !important;
  color: var(--cv-text-primary) !important;
}}

ul[data-baseweb="menu"] li,
div[role="listbox"] li,
div[role="option"] {{
  background-color: var(--cv-surface) !important;
  color: var(--cv-text-primary) !important;
}}

ul[data-baseweb="menu"] li:hover,
div[role="listbox"] li:hover,
div[role="option"]:hover,
div[role="option"][aria-selected="true"] {{
  background-color: var(--cv-primary-soft) !important;
  color: var(--cv-primary) !important;
}}

/* File Uploader */
div[data-testid="stFileUploader"] section {{
  background-color: var(--cv-surface-alt) !important;
  border: 1px dashed var(--cv-border-strong) !important;
  border-radius: 8px !important;
}}

div[data-testid="stFileUploader"] section * {{
  color: var(--cv-text-primary) !important;
}}

div[data-testid="stFileUploader"] button {{
  background-color: var(--cv-surface) !important;
  border: 1px solid var(--cv-border-strong) !important;
  color: var(--cv-text-primary) !important;
}}

/* Expanders & Forms */
div[data-testid="stExpander"] {{
  background-color: var(--cv-surface) !important;
  border: 1px solid var(--cv-border) !important;
  border-radius: 10px !important;
  box-shadow: var(--cv-shadow-sm) !important;
}}

div[data-testid="stExpander"] summary,
div[data-testid="stExpander"] summary * {{
  color: var(--cv-text-primary) !important;
  font-weight: 600 !important;
}}

div[data-testid="stForm"] {{
  background-color: var(--cv-surface-alt) !important;
  border: 1px solid var(--cv-border) !important;
  border-radius: 10px !important;
  padding: 20px !important;
}}

/* Alerts */
div[data-testid="stAlert"],
div[data-testid="stAlert"] * {{
  color: var(--cv-text-primary) !important;
}}

/* DataFrames & Tables (keep crisp light canvas backing so Glide grid ink stays razor sharp) */
div[data-testid="stDataFrame"] {{
  background-color: #FFFFFF !important;
  border: 1px solid var(--cv-border) !important;
  border-radius: 10px !important;
  overflow: hidden;
  box-shadow: var(--cv-shadow-sm);
}}

/* Chat Messages & Chat Input */
div[data-testid="stChatMessage"] {{
  background-color: var(--cv-surface-alt) !important;
  border: 1px solid var(--cv-border) !important;
  border-radius: 10px !important;
  padding: 14px 16px !important;
  margin-bottom: 10px !important;
}}

div[data-testid="stChatMessage"] *,
div[data-testid="stChatMessage"] p {{
  color: var(--cv-text-primary) !important;
}}

div[data-testid="stChatInput"] > div {{
  background-color: var(--cv-surface) !important;
  border: 1px solid var(--cv-border-strong) !important;
  border-radius: 10px !important;
}}

/* Certivva Custom HTML Components */
.cv-strip {{
  background: linear-gradient(90deg, #070B14 0%, #0F172A 55%, #003B94 100%);
  color: #F8FAFC;
  padding: 9px 18px;
  border-radius: 10px;
  font-size: 13.5px;
  font-weight: 600;
  border: 1px solid rgba(96, 165, 250, 0.32);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}}

.cv-strip span {{
  color: #F1F5F9;
}}

.cv-strip-badge {{
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #BFDBFE !important;
  background: rgba(37, 99, 235, 0.30);
  border: 1px solid rgba(147, 197, 253, 0.45);
  padding: 3px 10px;
  border-radius: 999px;
}}

.cv-strip-dot {{
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #38BDF8;
  display: inline-block;
}}

.cv-navbar {{
  background: var(--cv-surface);
  border: 1px solid var(--cv-border);
  border-radius: 10px;
  padding: 12px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  box-shadow: var(--cv-shadow-sm);
}}

.cv-brand-wrap {{
  display: flex;
  align-items: center;
  gap: 12px;
  color: {p['logo_stroke']};
}}

.cv-brand-title {{
  font-family: var(--cv-font-heading);
  font-size: 20px;
  font-weight: 800;
  color: var(--cv-text-primary);
  letter-spacing: -0.025em;
  line-height: 1.1;
}}

.cv-brand-pill {{
  font-size: 11px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--cv-primary);
  background: var(--cv-primary-soft);
  border: 1px solid var(--cv-primary-border);
  padding: 3px 9px;
  border-radius: 999px;
}}

.cv-hero-banner {{
  background: linear-gradient(108deg, #081124 0%, #0B1F4A 52%, #0046AD 100%);
  border: 1px solid rgba(96, 165, 250, 0.32);
  border-radius: 16px;
  padding: 36px 40px;
  color: #FFFFFF;
  position: relative;
  overflow: hidden;
  box-shadow: 0 16px 40px rgba(8, 17, 36, 0.18);
  margin-top: 12px;
  margin-bottom: 18px;
}}

.cv-hero-eyebrow {{
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: #BFDBFE;
  margin-bottom: 14px;
}}

.cv-hero-eyebrow::before {{
  content: "";
  display: inline-block;
  width: 24px;
  height: 2px;
  background: #38BDF8;
  border-radius: 2px;
}}

.cv-hero-title {{
  font-family: var(--cv-font-heading) !important;
  font-size: clamp(28px, 3.6vw, 42px) !important;
  font-weight: 800 !important;
  color: #FFFFFF !important;
  line-height: 1.14;
  letter-spacing: -0.025em;
  margin: 0 0 14px 0;
}}

.cv-hero-subtitle {{
  color: #F1F5F9 !important;
  font-size: 16px;
  line-height: 1.6;
  max-width: 780px;
  margin: 0 0 20px 0;
}}

.cv-hero-metrics {{
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}}

.cv-hero-chip {{
  font-family: var(--cv-font-mono);
  font-size: 12px;
  font-weight: 600;
  color: #F8FAFC;
  background: rgba(255, 255, 255, 0.12);
  border: 1px solid rgba(255, 255, 255, 0.24);
  padding: 5px 12px;
  border-radius: 999px;
}}

.cv-trust-bar {{
  background: var(--cv-surface-alt);
  border: 1px solid var(--cv-border);
  border-radius: 10px;
  padding: 14px 22px;
  margin: 14px 0 24px 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  flex-wrap: wrap;
}}

.cv-trust-label {{
  font-size: 11.5px;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--cv-text-primary);
}}

.cv-trust-items {{
  display: flex;
  align-items: center;
  gap: 20px;
  flex-wrap: wrap;
}}

.cv-trust-item {{
  font-size: 14px;
  font-weight: 700;
  color: var(--cv-text-secondary);
}}

.cv-feat-card {{
  background: var(--cv-surface);
  border: 1px solid var(--cv-border);
  border-top: 3.5px solid var(--cv-primary);
  border-radius: 12px;
  padding: 22px 22px 18px 22px;
  box-shadow: var(--cv-shadow-sm);
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
  height: 100%;
  margin-bottom: 12px;
}}

.cv-feat-card:hover {{
  transform: translateY(-3px);
  box-shadow: var(--cv-shadow-md);
  border-color: var(--cv-primary-border);
  border-top-color: var(--cv-primary);
}}

.cv-feat-top {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}}

.cv-feat-num {{
  font-family: var(--cv-font-mono);
  font-size: 11.5px;
  font-weight: 800;
  color: #FFFFFF;
  background: #0B1220;
  padding: 3px 9px;
  border-radius: 6px;
}}

.cv-feat-pill {{
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--cv-primary);
  background: var(--cv-primary-soft);
  border: 1px solid var(--cv-primary-border);
  padding: 3px 9px;
  border-radius: 6px;
}}

.cv-feat-title {{
  font-family: var(--cv-font-heading);
  font-size: 17.5px;
  font-weight: 800;
  color: var(--cv-text-primary);
  margin-bottom: 8px;
  line-height: 1.3;
}}

.cv-feat-desc {{
  font-size: 14.5px;
  color: var(--cv-text-secondary);
  line-height: 1.55;
  margin-bottom: 14px;
}}

.cv-feat-tags {{
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding-top: 12px;
  border-top: 1px solid var(--cv-divider);
}}

.cv-feat-tag {{
  font-size: 11.5px;
  font-weight: 600;
  color: var(--cv-tag-text);
  background: var(--cv-tag-bg);
  padding: 3px 8px;
  border-radius: 4px;
}}

.cv-page-banner {{
  background: var(--cv-surface);
  border: 1px solid var(--cv-border);
  border-left: 4px solid var(--cv-primary);
  border-radius: 12px;
  padding: 20px 24px;
  margin-top: 12px;
  margin-bottom: 20px;
  box-shadow: var(--cv-shadow-sm);
}}

.cv-breadcrumb {{
  font-size: 12.5px;
  color: var(--cv-text-muted);
  margin-bottom: 8px;
  font-weight: 600;
}}

.cv-breadcrumb span {{
  color: var(--cv-text-primary);
  font-weight: 700;
}}

.cv-banner-badge {{
  display: inline-block;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--cv-primary);
  background: var(--cv-primary-soft);
  border: 1px solid var(--cv-primary-border);
  padding: 3px 9px;
  border-radius: 6px;
  margin-bottom: 8px;
}}

.cv-page-title {{
  font-family: var(--cv-font-heading);
  font-size: 24px;
  font-weight: 800;
  color: var(--cv-text-primary);
  margin: 0 0 4px 0;
  letter-spacing: -0.02em;
}}

.cv-page-sub {{
  font-size: 14.5px;
  color: var(--cv-text-secondary) !important;
  margin: 0;
  line-height: 1.5;
}}

.cv-sidebar-brand {{
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 4px 14px 4px;
  border-bottom: 1px solid var(--cv-divider);
  margin-bottom: 14px;
  color: {p['logo_stroke']};
}}

.cv-user-card {{
  background: var(--cv-surface-alt);
  border: 1px solid var(--cv-border);
  border-radius: 10px;
  padding: 12px;
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
}}

.cv-user-avatar {{
  width: 36px;
  height: 36px;
  border-radius: 999px;
  background: var(--cv-primary);
  color: #FFFFFF !important;
  font-size: 13px;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}}

.cv-user-name {{
  font-size: 13.5px;
  font-weight: 700;
  color: var(--cv-text-primary);
  line-height: 1.25;
}}

.cv-user-role {{
  font-size: 12px;
  font-weight: 500;
  color: var(--cv-text-muted);
}}
</style>
""".strip()


def apply_certiva_plotly(fig: Any, theme_mode: str = "light", height: Optional[int] = None) -> Any:
    """Apply Certivva enterprise chart styling to a Plotly figure."""
    p = get_palette(theme_mode)
    layout_kwargs: Dict[str, Any] = {
        "template": p["plotly_template"],
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": p["plotly_plot_bg"],
        "font": dict(
            family="Source Sans 3, Inter, -apple-system, BlinkMacSystemFont, sans-serif",
            color=p["plotly_font"],
            size=13,
        ),
        "colorway": p["plotly_colors"],
        "margin": dict(l=14, r=14, t=28, b=14),
    }
    if height is not None:
        layout_kwargs["height"] = height
    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(gridcolor=p["plotly_grid"], zerolinecolor=p["plotly_grid"])
    fig.update_yaxes(gridcolor=p["plotly_grid"], zerolinecolor=p["plotly_grid"])
    return fig
