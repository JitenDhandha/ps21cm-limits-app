import tomllib
import streamlit as st

# Load from .streamlit/config.toml
with open(".streamlit/config.toml", "rb") as f:
    theme = tomllib.load(f)['theme']
    primaryColor = theme.get("primaryColor")
    textColor = theme.get("textColor")
    backgroundColor = theme.get("backgroundColor")
    secondaryBackgroundColor = theme.get("secondaryBackgroundColor")

def apply_css():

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
            color: {primaryColor};
        }}
        .app-telescope-heading {{
            font-size: 1.15rem;
            font-weight: 600;
            color: {primaryColor};
            opacity: 0.75;
        }}
        section[data-testid="stSidebar"] {{
            background:
                radial-gradient(circle at top left, {_color_to_rgba(primaryColor,0.15)}, transparent 60%),
                linear-gradient(180deg, {backgroundColor} 0%, {backgroundColor} 100%);
            border-right: 1px solid rgba(255, 255, 255, 0.1);
        }}
        </style>
        ''',
        unsafe_allow_html=True,
    )
