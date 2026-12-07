import tempfile
import tomllib
from pathlib import Path
import streamlit as st
import pandas as pd
import plot
import eor_limits

# Load from .streamlit/config.toml
with open(".streamlit/config.toml", "rb") as f:
    config = tomllib.load(f)['theme']
    primaryColor = config.get("primaryColor")
    textColor = config.get("textColor")
    backgroundColor = config.get("backgroundColor")
    secondaryBackgroundColor = config.get("secondaryBackgroundColor")

def _apply_css():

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

@st.cache_data
def load_limits():
    list_limits = []
    for name in eor_limits.KNOWN_LIMITS:
        limit = eor_limits.load_limit_data(name)
        list_limits.append({
            'fname': f"{limit.author}{limit.year}" if 'HERA' not in limit.author else f'HERA{limit.year}',
            'telescope': limit.telescope,
            'year': limit.year,
            'doi': limit.doi,
            'limit': limit,
            'checkbox': None
        })
    # Sort limits by telescope and year
    df_limits = pd.DataFrame(list_limits).sort_values(by=['telescope', 'year'])
    return df_limits

@st.cache_data
def load_theories():
    list_theories = []
    for name in eor_limits.KNOWN_THEORIES:
        theory = eor_limits.load_theory_model(name)
        list_theories.append({
            'paper': f"{theory.author} {theory.year}",
            'model': theory.telescope,
            'doi': theory.doi,
            'dataset': theory,
            'checkbox': None
        })
    df_theories = pd.DataFrame(list_theories)
    return df_theories

def load_uploaded_limit(uploaded_file):
    # eor_limits loads limits from files, so write the upload to a temporary one
    with tempfile.TemporaryDirectory() as tmp_dir:
        path = Path(tmp_dir) / Path(uploaded_file.name).name
        path.write_bytes(uploaded_file.getvalue())
        return eor_limits.load_limit_data(path)

def select_data(dataset, z_range, k_range, year_range, lowest_only=False):
    if dataset.year is not None and not year_range[0] <= dataset.year <= year_range[1]:
        return None
    try:
        dataset = dataset.select_z_range(*z_range).select_k_range(*k_range)
        if lowest_only:
            dataset = dataset.select_lowest_delta_squared(per_z=True, per_tag=False)
    except ValueError: # nothing inside the ranges, or no lowest value (all NaN)
        return None
    return dataset

def main():

    # Page configuration
    st.set_page_config(page_title="21-cm Power Spectrum Limits Plotter",
                       page_icon="📡",
                       layout='wide')

    _apply_css()
    
    st.markdown(
        f'''
        <div style="padding: 0.15rem 0 0.5rem 0;">
            <div style="font-size: 3rem; font-weight: 800; line-height: 1.05; color:{primaryColor}">📡 21-cm Power Spectrum Limits Plotter</div>
            <div style="font-size: 0.95rem; opacity: 0.75; margin-top: 0.35rem"> by Jiten Dhandha, last updated 07 December 2026</div>
            <div style="margin-top: 0.75rem; margin-bottom: 1rem; line-height: 1.55;">
                An interactive tool to visualize published 21-cm power spectrum upper limits from interferometric experiments.
                Select datasets from the sidebar and customize the plot using the options below. Hover over the data points
                for more info, click on legend items to toggle visibility, and double-click to isolate a dataset.
            </div>
        </div>
        ''',
        unsafe_allow_html=True,
    )
    
    # Sidebar for limit and theory selection
    with st.sidebar:

        # Upload own limits, each with its own checkbox (keyed by the file, in case two share a name)
        with st.container(border=True):
            st.markdown('<div class="app-section-title">Upload your own data</div>', unsafe_allow_html=True)
            uploaded_limits = st.file_uploader("For data protection, hover over info icon", type=['yaml'],
                                                 help="""
                                                 Uploaded datasets are stored in-memory on the server for processing during your session.
                                                 They are not saved anywhere permanently, and not accessible to any other app users.
                                                 Only the main author (Jiten Dhandha) has access to the server logs,
                                                 which do not display the contents of uploaded files.
                                                 """,
                                                 accept_multiple_files=True)
            list_uploads = []
            for uploaded_limit in uploaded_limits:
                try:
                    user_limit = load_uploaded_limit(uploaded_limit)
                    fname = f"{user_limit.author}{user_limit.year}" if 'HERA' not in user_limit.author else f'HERA{user_limit.year}'
                    with st.container(horizontal=True, gap="xsmall"):
                        checkbox = st.checkbox(fname, value=False, key=f"upload_{uploaded_limit.file_id}")
                        if user_limit.doi: # Add DOI link if available
                            st.markdown(f"<a href='https://doi.org/{user_limit.doi}' target='_blank' style='text-decoration: none;'>🔗</a>",
                                        unsafe_allow_html=True)
                    list_uploads.append({
                        'fname': fname,
                        'telescope': user_limit.telescope,
                        'year': user_limit.year,
                        'doi': user_limit.doi,
                        'limit': user_limit,
                        'checkbox': checkbox
                    })
                except Exception as e:
                    st.error(f"Failed to load dataset: {e}")
            df_uploads = pd.DataFrame(list_uploads)

        # Limit selection checkboxes, grouped by telescope
        with st.container(border=True):
            st.markdown('<div class="app-section-title">Observational limits</div>', unsafe_allow_html=True)
            df_limits = load_limits()
            with st.container(horizontal=True, gap="xsmall"):
                st.markdown("Select/Deselect all")
                select_all = st.checkbox("", value=False, key="select_all")
            for telescope, group in df_limits.groupby('telescope', sort=False):
                with st.container(horizontal=True, gap="xsmall"):
                    st.markdown(f'<div class="app-telescope-heading">{telescope}</div>', unsafe_allow_html=True)
                    select_all_telescope = st.checkbox("", value=False, key=f"select_all_{telescope}")
                for idx, row in group.iterrows():
                    with st.container(horizontal=True, gap="xsmall"):
                        df_limits.at[idx, 'checkbox'] = st.checkbox(row['fname'], value=select_all or select_all_telescope)
                        if row['doi']: # Add DOI link if available
                            st.markdown(f"<a href='https://doi.org/{row['doi']}' target='_blank' style='text-decoration: none;'>🔗</a>",
                                        unsafe_allow_html=True)

        # Theory model selection checkboxes, grouped by paper
        with st.container(border=True):
            st.markdown('<div class="app-section-title">Theory models</div>', unsafe_allow_html=True)
            df_theories = load_theories()
            with st.container(horizontal=True, gap="xsmall"):
                st.markdown("Select/Deselect all")
                select_all_theories = st.checkbox("", value=False, key="select_all_theories")
            for paper, group in df_theories.groupby('paper', sort=False):
                with st.container(horizontal=True, gap="xsmall"):
                    st.markdown(f'<div class="app-telescope-heading">{paper}</div>', unsafe_allow_html=True)
                    select_all_paper = st.checkbox("", value=False, key=f"select_all_theory_{paper}")
                for idx, row in group.iterrows():
                    with st.container(horizontal=True, gap="xsmall"):
                        df_theories.at[idx, 'checkbox'] = st.checkbox(row['model'], value=select_all_theories or select_all_paper)
                        if row['doi']: # Add DOI link if available
                            st.markdown(f"<a href='https://doi.org/{row['doi']}' target='_blank' style='text-decoration: none;'>🔗</a>",
                                        unsafe_allow_html=True)
        selected_theories = [row['dataset'] for idx, row in df_theories.iterrows() if row['checkbox']]

    # Two columns: left for options, right for plot
    columns = st.columns([1,3])
    bottom_left_cell = columns[0].container(border=True, height="stretch", vertical_alignment="center")
    cont_plot = columns[1].container(border=True, height="stretch", vertical_alignment="center")
    
    # Options area
    with bottom_left_cell:
        st.markdown('<div class="app-section-title">Plotting options</div>', unsafe_allow_html=True)
        plot_type = st.radio(
            "Plot type:", 
            options=['line', 'scatter'],
            format_func=lambda x: 'Line plot' if x=='line' else 'Scatter plot',
        )
        x_axis = st.radio(
            "$x$ axis:", 
            options=['k', 'z'],
            format_func=lambda x: 'Wavenumber $k$' if x=='k' else 'Redshift $z$',
        )
        x_axis_errors = st.toggle("Show $x$ axis error bars", value=False)
        x_axis_log = st.toggle("Logarithmic $x$ axis", value=(x_axis=='k'))
        y_axis = st.radio(
            "$y$ axis:", 
            options=['delta_sq', 'power'],
            format_func=lambda x: r'Dimensionless $\Delta^2(k)$' if x=='delta_sq' else 'Power $P(k)$',
        )
        lowest_only = st.toggle("Show only lowest limits per $z$-bin", value=False)
        z_range = st.slider("$z$ range", min_value=5.0, max_value=30.0, value=(5.0,30.0), step=0.1)
        log_k_range = st.slider(r"$\log(k)$ range", min_value=-3.0, max_value=2.0, value=(-3.0,2.0), step=0.1)
        year_range = st.slider("Year range", min_value=2010, max_value=2030, value=(2010,2030), step=1)
        # Theories are shown at one redshift when plotted against k, and at one k against z
        theory_z, theory_k = 8.0, 0.25
        if selected_theories and x_axis == 'k':
            theory_z = st.slider("Theory redshift $z$", min_value=5.0, max_value=30.0, value=theory_z, step=0.1)
        elif selected_theories and x_axis == 'z':
            theory_k = st.slider("Theory $k$ ($h$/Mpc)", min_value=0.05, max_value=1.0, value=theory_k, step=0.01)

    # Custom plot kwargs (needed first for plot_kwargs_dict to be defined)
    with st.expander("Customize plot appearance"):
        st.markdown("Provide a Python dictionary to customize the appearance of each dataset. \
                    The keys should be the dataset identifiers (e.g. `'HERA2026'`), and the values should be dictionaries containing Plotly marker/line properties. \
                    e.g. `{'HERA2026': {'marker': {'symbol': 'star', 'size': 4}, 'line': {'shape': 'hvh'}, 'color': 'green'}}`")
        plot_kwargs_code = st.text_area("plot_kwargs_dict:", "{}")
        try:
            plot_kwargs_dict = eval(plot_kwargs_code, {"__builtins__": {}})
        except Exception as e:
            st.warning(f"Invalid plot_kwargs_dict: {e}")
            plot_kwargs_dict = {}
    
    # Add the uploaded limits after the known ones
    df_limits = pd.concat([df_limits, df_uploads], ignore_index=True)

    # Cut the ticked limits down to what is plotted (None if unticked or nothing is left)
    k_range = (10**log_k_range[0], 10**log_k_range[1])
    df_limits['plotted'] = [select_data(row['limit'], z_range, k_range, year_range, lowest_only) if row['checkbox'] else None
                            for idx, row in df_limits.iterrows()]
    limits = [limit for limit in df_limits['plotted'] if limit is not None]

    # Cut the ticked theories to one redshift (x axis k) or one k (x axis z), then to the ranges
    theories = [select_data(theory.select_closest_z(theory_z) if x_axis == 'k' else theory.select_closest_k(theory_k),
                            z_range, k_range, year_range)
                for theory in selected_theories]
    theories = [theory for theory in theories if theory is not None]

    # Plot area
    with cont_plot:
        st.markdown('<div class="app-section-title">Plot area</div>', unsafe_allow_html=True)
        fig = plot.plot(
            limits,
            theories=theories,
            x_axis=x_axis,
            y_axis=y_axis,
            plot_type=plot_type,
            x_axis_log=x_axis_log,
            x_axis_errors=x_axis_errors,
            plot_kwargs_dict=plot_kwargs_dict
        )
        st.plotly_chart(fig, width="stretch", height="stretch")

    # Show raw data
    with st.expander("Show raw data of selected datasets"):
        for idx, row in df_limits.iterrows():
            if row['plotted'] is not None:
                st.markdown(f'<div class="app-telescope-heading">{row["fname"]}</div>', unsafe_allow_html=True)
                st.dataframe(row['plotted'].data.as_pandas_df())
            
        
if __name__ == "__main__":
    main()