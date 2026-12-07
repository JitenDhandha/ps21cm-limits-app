import subprocess
import tomllib
import streamlit as st

# Load from .streamlit/config.toml
with open(".streamlit/config.toml", "rb") as f:
    theme = tomllib.load(f)['theme']
    PRIMARY_COLOR = theme.get("primaryColor")
    TEXT_COLOR = theme.get("textColor")
    BACKGROUND_COLOR = theme.get("backgroundColor")
    SECONDARY_BACKGROUND_COLOR = theme.get("secondaryBackgroundColor")

# Theme colors to loop through
THEMES = [
    "#9CB080", # sage
    "#74b2c7", # dusty blue
    "#af9ecd", # lavender
    "#cd95a6", # pink
    "#d29a6c", # orange
]

# Load the intro from README.md (between the app-intro markers)
with open("README.md") as f:
    INTRO = f.read().split("<!-- app-intro-start -->")[1].split("<!-- app-intro-end -->")[0].strip()

# Date of the last commit on the branch, for the "last updated" line (None if git is unavailable)
try:
    LAST_UPDATED = subprocess.run(["git", "log", "-1", "--format=%cd", "--date=format:%d %B %Y"],
                                  capture_output=True, text=True, check=True).stdout.strip()
except (OSError, subprocess.CalledProcessError):
    LAST_UPDATED = None

def apply_css(primary):

    def _color_to_rgba(color, alpha):
        """Convert a hex color to an rgba string with the given alpha value."""
        color = color.lstrip('#')
        r, g, b = tuple(int(color[i:i+2], 16) for i in (0, 2, 4))
        return f'rgba({r}, {g}, {b}, {alpha})'

    st.markdown(
        f'''
        <style>
        .block-container {{
            padding-top: 2.5rem;
            padding-bottom: 1.5rem;
            max-width: 1480px;
        }}
        .app-section-title {{
            font-size: 1.5rem;
            font-weight: 700;
            margin: 0.1rem 0 0.65rem 0;
            color: {primary};
        }}
        .app-telescope-heading {{
            font-size: 1.15rem;
            font-weight: 600;
            color: {primary};
            opacity: 0.75;
        }}
        section[data-testid="stSidebar"] {{
            background:
                radial-gradient(circle at top left, {_color_to_rgba(primary,0.15)}, transparent 60%),
                linear-gradient(180deg, {BACKGROUND_COLOR} 0%, {BACKGROUND_COLOR} 100%);
            border-right: 1px solid rgba(255, 255, 255, 0.1);
        }}
        </style>
        ''',
        unsafe_allow_html=True,
    )
