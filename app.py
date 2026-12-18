import streamlit as st
from pathlib import Path
from config import APP_NAME, APP_VERSION
from database.db import initialize_database

st.set_page_config(page_title=f"{APP_NAME} · Career workspace",page_icon="💼",layout="wide",initial_sidebar_state="expanded")
initialize_database()

# Start the optional local scheduler once per Streamlit server process.
try:
    from modules.scheduler import start_scheduler
    start_scheduler()
except Exception:
    pass

CSS=(Path(__file__).parent/"assets"/"styles.css").read_text(encoding="utf-8")
if st.session_state.get("jp_theme","Dark")=="Light":
    CSS += """
    <style>
    .stApp{background:#f4f6fc!important;color:#172033!important}
    h1,h2,h3,[data-testid="stMarkdownContainer"]{color:#172033!important}
    [data-testid="stSidebar"]{background:#e9eef8!important}
    [data-testid="stSidebar"] *{color:#26334d!important}
    [data-testid="stMetric"]{background:#fff!important;border:1px solid #dce3ef!important}
    [data-testid="stMetricValue"]{color:#172033!important}
    [data-testid="stMetricLabel"]{color:#64748b!important}
    .jp-hero,.jp-card{background:#fff!important;border:1px solid #dce3ef!important}
    .jp-muted{color:#64748b!important}
    .stTextInput input,.stTextArea textarea,.stSelectbox div[data-baseweb="select"],.stDateInput input{background:#fff!important;color:#172033!important}
    [data-testid="stExpander"]{background:#fff!important;border-color:#dce3ef!important}
    </style>
    """
st.markdown(f"<style>{CSS}</style>",unsafe_allow_html=True)

PAGES=["Overview","My Profile","Resume Analyzer","Resume Optimizer","Find Jobs","Recommended Jobs","AI Job Matching","Cover Letter Studio","Application Assistant","Application Tracker","Career Analytics","Settings & Data"]
ICONS={"Overview":"⌂","My Profile":"♙","Resume Analyzer":"▤","Resume Optimizer":"✦","Find Jobs":"⌕","Recommended Jobs":"◎","AI Job Matching":"⇄","Cover Letter Studio":"✉","Application Assistant":"✎","Application Tracker":"▣","Career Analytics":"▥","Settings & Data":"⚙"}
if st.session_state.get("nav_target") in PAGES:
    st.session_state["jp_nav"] = st.session_state.pop("nav_target")
if st.session_state.get("jp_nav") not in PAGES:
    st.session_state["jp_nav"]="Overview"
with st.sidebar:
    st.markdown("<div style='padding:8px 4px 16px'><div style='font-size:1.55rem;font-weight:850;letter-spacing:-.05em'>💼 JobPilot</div><div style='font-size:.76rem;color:#91a2c2'>Your personal career workspace</div></div>",unsafe_allow_html=True)
    groups=[("START",["Overview"]),("PREPARE",["My Profile","Resume Analyzer","Resume Optimizer"]),("DISCOVER",["Find Jobs","Recommended Jobs","AI Job Matching"]),("APPLY",["Cover Letter Studio","Application Assistant","Application Tracker"]),("INSIGHTS & SETTINGS",["Career Analytics","Settings & Data"])]
    for heading,items in groups:
        st.markdown(f'<div class="jp-nav-caption">{heading}</div>',unsafe_allow_html=True)
        for item in items:
            if st.button(f"{ICONS[item]}   {item}",key=f"nav_{item}",use_container_width=True,type="primary" if st.session_state["jp_nav"]==item else "secondary"):
                st.session_state["jp_nav"]=item
                st.rerun()
    page=st.session_state["jp_nav"]
    st.divider()
    theme=st.selectbox("Appearance",["Dark","Light"],index=0 if st.session_state.get("jp_theme","Dark")=="Dark" else 1,key="jp_theme_select")
    if theme != st.session_state.get("jp_theme"):
        st.session_state.jp_theme=theme; st.rerun()
    st.caption(f"Version {APP_VERSION} · Local-first")

# Main workspace header
st.markdown(f"<div style='display:flex;justify-content:space-between;align-items:center;margin:0 0 14px'><div style='color:#8fa0bd;font-size:.78rem;font-weight:700;letter-spacing:.12em'>JOBPILOT / {page.upper()}</div><div style='color:#8493ad;font-size:.75rem'>Personal career workspace</div></div>",unsafe_allow_html=True)

if page=="Overview":
    from pages.workspace import render_dashboard; render_dashboard()
elif page=="My Profile":
    from pages.profile import render_profile; render_profile()
elif page=="Resume Analyzer":
    from pages.resume import render_resume; render_resume()
elif page=="Resume Optimizer":
    from pages.optimizer import render_optimizer; render_optimizer()
elif page=="Find Jobs":
    from pages.jobs import render_jobs; render_jobs()
elif page=="AI Job Matching":
    from pages.matching import render_matching; render_matching()
elif page=="Recommended Jobs":
    from pages.workspace import render_recommended; render_recommended()
elif page=="Cover Letter Studio":
    from pages.workspace import render_cover_letter; render_cover_letter()
elif page=="Application Assistant":
    from pages.workspace import render_application_assistant; render_application_assistant()
elif page=="Application Tracker":
    from pages.workspace import render_tracker; render_tracker()
elif page=="Career Analytics":
    from pages.workspace import render_reports; render_reports()
elif page=="Settings & Data":
    from pages.workspace import render_settings; render_settings()

st.divider()
st.caption("JobPilot · Local data storage · Review every AI-assisted suggestion before using it · Applications are never submitted automatically.")
