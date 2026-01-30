import streamlit as st
import json
import os
import math
from utils import calculate_weighted_user_score, get_subset_max_weighted, calculate_effective_thresholds, calculate_pum

# Page Configuration
st.set_page_config(
    page_title="PUM Calculator",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load Data
@st.cache_data
def load_data():
    base_path = os.path.dirname(__file__)
    data_dir = os.path.join(base_path, 'data')
    if not os.path.exists(data_dir):
        return {}, {}
    with open(os.path.join(data_dir, 'igcse_thresholds.json'), 'r') as f:
        igcse = json.load(f)
    with open(os.path.join(data_dir, 'alevel_thresholds.json'), 'r') as f:
        alevel = json.load(f)
    return igcse, alevel

igcse_data, alevel_data = load_data()

# Styling - Robust Helvetica and Grey Theme
st.markdown("""
<style>
    /* Dark Theme - Not pure black */
    .stApp {
        background-color: #1a1a1a;
        color: #f0f0f0;
    }
    
    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: #242424;
        border-right: 1px solid #333;
    }
    
    /* Input Boxes */
    .stNumberInput input {
        background-color: #2c2c2c !important;
        color: #ffffff !important;
        border: 1px solid #444 !important;
        height: 42px !important;
    }
    
    /* Ensure columns are vertically aligned */
    [data-testid="column"] {
        display: flex;
        flex-direction: column;
        justify-content: center;
    }

    /* Target the container of the number input to match height */
    div[data-testid="stNumberInput"] {
        margin-bottom: 0px !important;
        width: 100% !important;
    }

    /* Remove default margins from markdown text in aligned rows */
    [data-testid="column"] .stMarkdown p {
        margin-bottom: 0px !important;
        padding-top: 0px !important;
    }
    
    /* Result Display */
    .result-box {
        background-color: #242424;
        border: 1px solid #333;
        padding: 2rem;
        border-radius: 4px;
        text-align: center;
    }
    .result-value {
        font-size: 3rem;
        font-weight: 200;
        margin-top: 0.5rem;
    }
    .result-label {
        font-size: 0.8rem;
        text-transform: uppercase;
        color: #888;
        letter-spacing: 1px;
    }

    /* Custom Table Workaround Styling */
    .table-header {
        background-color: #2c2c2c;
        color: #888;
        font-size: 0.75rem;
        text-transform: uppercase;
        font-weight: 500;
        padding: 10px;
        border-bottom: 2px solid #333;
    }
    .table-row {
        background-color: #242424;
        padding: 12px;
        border-bottom: 1px solid #333;
        font-size: 0.9rem;
    }
    .paper-label {
        font-weight: 600;
        color: #fff;
        margin-right: 5px;
    }
    .paper-name {
        color: #888;
        font-size: 0.85em;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- SIDEBAR -----------------
st.sidebar.title("Configuration")
level = st.sidebar.selectbox("Level", ["IGCSE", "AS & A Level"])
data_source = igcse_data if level == "IGCSE" else alevel_data

subject_options = list(data_source.keys())
if not subject_options:
    st.sidebar.warning("Missing data.")
    st.stop()
    
subject_code = st.sidebar.selectbox(
    "Subject",
    options=subject_options,
    format_func=lambda x: f"{data_source[x]['name']} ({x})"
)

current_subject = data_source[subject_code]
all_components = current_subject["components"]

st.sidebar.markdown("---")
st.sidebar.subheader("Select Papers")

selected_comp_ids = []
for comp_id, comp_data in all_components.items():
    full_label = f"{comp_id} - {comp_data.get('name', 'Paper')}"
    if st.sidebar.checkbox(full_label, value=True, key=f"sidebar_{comp_id}"):
        selected_comp_ids.append(comp_id)

# ----------------- MAIN CONTENT -----------------
st.title("PUM Calculator")
st.markdown(f"<p style='color: #888; margin-top: -15px;'>{current_subject['name']} ({subject_code})</p>", unsafe_allow_html=True)

if not selected_comp_ids:
    st.warning("Please select papers from the sidebar.")
    st.stop()

st.markdown("---")
st.subheader("Enter Marks")

# Header row
hc1, hc2, hc3, hc4 = st.columns([3.5, 2, 2, 1])
hc1.markdown("**Component**")
hc2.markdown("**Raw Mark**")
hc3.markdown("**Total**")
hc4.markdown("**Weight**")

user_inputs = {}
component_meta = {}
errors = []

for comp_id in selected_comp_ids:
    meta = all_components[comp_id]
    c_name = meta.get('name', '')
    
    col1, col2, col3, col4 = st.columns([3.5, 2, 2, 1])
    
    with col1:
        # Paper number and name closer together
        st.markdown(f"**{comp_id}** — <span style='font-size: 0.9em; color: #aaa;'>{c_name}</span>", unsafe_allow_html=True)
    
    with col2:
        raw = st.number_input("", min_value=0, step=1, key=f"raw_in_{subject_code}_{comp_id}", label_visibility="collapsed")
    
    with col3:
        total = st.number_input("", min_value=1, step=1, value=int(meta['max']), key=f"tot_in_{subject_code}_{comp_id}", label_visibility="collapsed")
    
    with col4:
        st.markdown(f"x{meta['weight']}")
        
    if raw > total:
        errors.append(f"Validation Error ({comp_id}): Mark {raw} exceeds total {total}.")
        
    user_inputs[comp_id] = {"raw": raw, "max": total}
    component_meta[comp_id] = {"max": float(meta['max']), "weight": float(meta['weight'])}

if errors:
    for e in errors:
        st.error(e)
    st.stop()

st.markdown("<br>", unsafe_allow_html=True)
if st.button("Calculate Result", type="primary"):
    # Calculation Logic
    weighted_score = calculate_weighted_user_score(user_inputs, component_meta)
    subset_max_weighted = get_subset_max_weighted(selected_comp_ids, component_meta)
    
    eff_thresholds = calculate_effective_thresholds(
        subset_max_weighted,
        current_subject["thresholds"],
        current_subject["max_weighted"]
    )
    
    pum_val, grade_val = calculate_pum(weighted_score, eff_thresholds, subset_max_weighted)
    
    # Result-dependent colors
    grade_colors = {
        "A*": "#4ade80", "A": "#4ade80",
        "B": "#facc15", "C": "#facc15",
        "D": "#fb923c", "E": "#fb923c",
        "F": "#f87171", "G": "#f87171", "U": "#f87171"
    }
    accent_color = grade_colors.get(grade_val, "#ffffff")

    # Results Row
    st.markdown("<br><br>", unsafe_allow_html=True)
    res_col1, res_col2, res_col3 = st.columns(3)
    
    with res_col1:
        st.markdown(f"""
            <div class="result-box" style="height: 180px; display: flex; flex-direction: column; justify-content: center;">
                <div class="result-label" style="font-size: 1.25rem; letter-spacing: 2px; font-weight: 500;">Weighted Total</div>
                <div class="result-value" style="font-size: 3rem;">{math.floor(weighted_score)}<span style="font-size:0.5em; opacity:0.5"> / {math.floor(subset_max_weighted)}</span></div>
            </div>
        """, unsafe_allow_html=True)
    with res_col2:
        st.markdown(f"""
            <div class="result-box" style="height: 180px; display: flex; flex-direction: column; justify-content: center;">
                <div class="result-label" style="font-size: 1.25rem; letter-spacing: 2px; font-weight: 500;">Grade</div>
                <div class="result-value" style="font-size: 4rem; color: {accent_color};">{grade_val}</div>
            </div>
        """, unsafe_allow_html=True)
    with res_col3:
        st.markdown(f"""
            <div class="result-box" style="height: 180px; display: flex; flex-direction: column; justify-content: center;">
                <div class="result-label" style="font-size: 1.25rem; letter-spacing: 2px; font-weight: 500;">PUM</div>
                <div class="result-value" style="font-size: 4rem; color: {accent_color};">{pum_val}%</div>
            </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown("---")
    # Breakdown Table - Improved Multi-column Workaround
    st.subheader("Threshold Overview")
    st.caption("These thresholds are calculated as the median of the last 3 years (2023-2025) and extrapolated to your paper selection. They represent the minimum total weighted score required to achieve the grade level.")
    
    # Thresholds Grid
    t_cols = st.columns(len(eff_thresholds))
    for i, (grade, val) in enumerate(eff_thresholds.items()):
        t_cols[i].markdown(f"""
        <div style="background-color: #242424; border: 1px solid #333; padding: 10px; border-radius: 4px; text-align: center;">
            <div style="color: #888; font-size: 0.7rem; text-transform: uppercase;">{grade}</div>
            <div style="font-size: 1.2rem; font-weight: 300;">{math.floor(val)}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("Component Breakdown")
    
    # Custom Table Header - Updated Columns
    th1, th2, th3, th4 = st.columns([4, 2, 2, 2])
    with th1: st.markdown('<div class="table-header">Component</div>', unsafe_allow_html=True)
    with th2: st.markdown('<div class="table-header">Raw Input</div>', unsafe_allow_html=True)
    with th3: st.markdown('<div class="table-header">Weighted</div>', unsafe_allow_html=True)
    with th4: st.markdown('<div class="table-header">PUM Contribution</div>', unsafe_allow_html=True)

    for cid in selected_comp_ids:
        u = user_inputs[cid]
        m = component_meta[cid]
        std_equiv = (u['raw'] / u['max']) * m['max']
        w_score = std_equiv * m['weight']
        
        # Correct PUM Contribution: Portion of the final PUM score contributed by this paper
        if weighted_score > 0:
            pum_contribution = (w_score / weighted_score) * pum_val
        else:
            pum_contribution = 0
            
        c_name_full = all_components[cid].get('name', '')
        
        tr1, tr2, tr3, tr4 = st.columns([4, 2, 2, 2])
        with tr1: st.markdown(f'<div class="table-row"><b>{cid}</b> — {c_name_full}</div>', unsafe_allow_html=True)
        with tr2: st.markdown(f'<div class="table-row">{u["raw"]} / {u["max"]}</div>', unsafe_allow_html=True)
        with tr3: st.markdown(f'<div class="table-row">{math.floor(w_score)}</div>', unsafe_allow_html=True)
        with tr4: st.markdown(f'<div class="table-row">{pum_contribution:.1f}%</div>', unsafe_allow_html=True)
