"""
SETU — Premium Multi-Page Chat Interface (Enhanced 10/10 Edition)
Features: Multi-page nav, Profile form, Animated pipeline, Eligibility calculator,
          Conversation memory, Voice input, Dark mode, Scheme comparison,
          Helpline/CSC, Chat export (PDF/TXT/WhatsApp), Success stories, Feedback,
          Impact stats, Document checklist PDF, Deadline calendar, Rich chat cards
"""
import os, sys, json, time, datetime, base64, io, re, textwrap
import streamlit as st
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))

# Bridge Streamlit Cloud secrets to environment variables if not already set
if not os.getenv("GROQ_API_KEY"):
    try:
        if "GROQ_API_KEY" in st.secrets:
            os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]
    except Exception:
        pass

from agents.orchestrator import run_setu
from ingestion.chroma_store import SetuVectorStore
from ui.data_catalog import SCHEME_DB, CAT_COLORS, HELPLINES, SUCCESS_STORIES
from ui.stats_store import load_stats, save_stats
from ui.export_utils import generate_chat_text, generate_chat_pdf, generate_checklist_pdf

# ===== PAGE CONFIG =====
st.set_page_config(
    page_title="SETU - सेतु | AI Bridge to Your Rights",
    page_icon="🌉", layout="wide", initial_sidebar_state="expanded",
)


@st.cache_resource(show_spinner="Indexing government schemes database...")
def init_vector_store():
    """Initialize ChromaDB and auto-ingest scheme docs if empty (e.g. fresh cloud deploy)."""
    store = SetuVectorStore()
    store.ensure_populated()
    return store


init_vector_store()

# ===== DARK MODE STATE =====
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False

dm = st.session_state.dark_mode

# ===== THEME VARIABLES =====
ACTIVE_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
if dm:
    BG_MAIN = "#0b0f19"
    BG_MESH = (
        "radial-gradient(at 12% 15%, rgba(255, 153, 51, 0.14) 0px, transparent 48%), "
        "radial-gradient(at 88% 10%, rgba(59, 130, 246, 0.14) 0px, transparent 45%), "
        "radial-gradient(at 80% 88%, rgba(16, 185, 129, 0.10) 0px, transparent 48%), "
        "linear-gradient(180deg, #0b0f19 0%, #111827 100%)"
    )
    BG_CARD = "rgba(30, 34, 52, 0.78)"
    BG_CARD_HOVER = "rgba(42, 46, 68, 0.90)"
    TEXT_PRIMARY = "#F3F4F6"
    TEXT_SECONDARY = "#CBD5E1"
    TEXT_MUTED = "#94A3B8"
    BORDER_COLOR = "rgba(255,153,51,0.22)"
    CARD_BG = "rgba(30, 34, 52, 0.78)"
    CARD_TEXT = "#F3F4F6"
    INPUT_BG = "#1e2234"
else:
    BG_MAIN = "#FFFBF5"
    BG_MESH = (
        "radial-gradient(at 10% 10%, rgba(255, 153, 51, 0.16) 0px, transparent 45%), "
        "radial-gradient(at 90% 15%, rgba(16, 185, 129, 0.10) 0px, transparent 42%), "
        "radial-gradient(at 50% 90%, rgba(99, 102, 241, 0.08) 0px, transparent 50%), "
        "linear-gradient(180deg, #FFFBF5 0%, #FFF7ED 55%, #FFFFFF 100%)"
    )
    BG_CARD = "rgba(255, 255, 255, 0.84)"
    BG_CARD_HOVER = "rgba(255, 243, 224, 0.92)"
    TEXT_PRIMARY = "#2D1B00"
    TEXT_SECONDARY = "#4B5563"
    TEXT_MUTED = "#8B7355"
    BORDER_COLOR = "rgba(255, 179, 102, 0.45)"
    CARD_BG = "rgba(255, 255, 255, 0.84)"
    CARD_TEXT = "#2D1B00"
    INPUT_BG = "#ffffff"

# ===== ALL CSS =====
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=Noto+Sans+Devanagari:wght@300;400;500;600;700&display=swap');

:root {{
    --saffron: #FF9933; --saffron-dark: #E8850A; --saffron-light: #FFB366;
    --amber: #F5A623; --green: #10B981; --red: #EF4444; --yellow: #F59E0B;
    --blue: #3B82F6; --purple: #8B5CF6;
    --bg-card: {CARD_BG}; --text-primary: {CARD_TEXT}; --border: {BORDER_COLOR};
}}

.stApp {{
    font-family: 'Inter', 'Noto Sans Devanagari', sans-serif !important;
    background-color: {BG_MAIN} !important;
    background-image:
        radial-gradient({"rgba(255, 138, 0, 0.09)" if not dm else "rgba(255, 153, 51, 0.08)"} 1px, transparent 1px),
        {BG_MESH} !important;
    background-size: 26px 26px, 100% 100% !important;
    background-attachment: fixed !important;
    color: {TEXT_PRIMARY} !important;
}}
.ambient-orb {{
    position: fixed;
    border-radius: 50%;
    filter: blur(80px);
    pointer-events: none;
    z-index: 0;
    animation: floatOrb 18s ease-in-out infinite alternate;
}}
.ambient-orb-1 {{
    width: 420px; height: 420px;
    top: -120px; right: -80px;
    background: {"rgba(255, 153, 51, 0.16)" if not dm else "rgba(255, 153, 51, 0.12)"};
}}
.ambient-orb-2 {{
    width: 360px; height: 360px;
    bottom: -100px; left: 12%;
    background: {"rgba(16, 185, 129, 0.12)" if not dm else "rgba(59, 130, 246, 0.12)"};
    animation-delay: -9s;
}}
@keyframes floatOrb {{
    0% {{ transform: translate(0px, 0px) scale(1); }}
    50% {{ transform: translate(-25px, 20px) scale(1.08); }}
    100% {{ transform: translate(20px, -15px) scale(0.95); }}
}}
.stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp li, .stApp label, [data-testid="stMetricValue"], [data-testid="stMetricLabel"] {{
    color: {TEXT_PRIMARY};
}}
[data-testid="stExpander"] {{
    background: {CARD_BG} !important;
    backdrop-filter: blur(10px);
    border: 1px solid {BORDER_COLOR} !important;
    border-radius: 14px !important;
}}
#MainMenu, footer {{visibility: hidden;}}
header[data-testid="stHeader"] {{background: transparent;}}

/* Sidebar */
[data-testid="stSidebar"] {{
    background: radial-gradient(circle at 20% 0%, rgba(255,153,51,0.14) 0%, transparent 45%),
                linear-gradient(180deg, #0f172a 0%, #16213e 55%, #0b132b 100%) !important;
    border-right: 1px solid rgba(255,153,51,0.28) !important;
    box-shadow: 4px 0 24px rgba(0,0,0,0.22);
}}
[data-testid="stSidebar"] * {{ color: #E2E8F0 !important; }}
[data-testid="stSidebar"] .stMarkdown h3 {{
    color: #FFB366 !important; font-size: 0.78rem !important; font-weight: 700 !important;
    letter-spacing: 1.2px !important; text-transform: uppercase !important; margin: 0.3rem 0 0.5rem !important;
}}
[data-testid="stSidebar"] hr {{ border-color: rgba(255,153,51,0.18) !important; margin: 0.75rem 0 !important; }}

/* Sidebar Brand Header */
.sb-brand {{
    background: linear-gradient(145deg, rgba(255,153,51,0.16), rgba(255,255,255,0.03));
    border: 1px solid rgba(255,153,51,0.3);
    border-radius: 16px;
    padding: 1rem 0.75rem;
    text-align: center;
    box-shadow: 0 8px 24px rgba(0,0,0,0.2);
}}
.sb-logo {{
    display: inline-block; font-size: 2.3rem;
    animation: gentleFloat 4s ease-in-out infinite;
    filter: drop-shadow(0 4px 10px rgba(255,153,51,0.4));
}}
@keyframes gentleFloat {{ 0%, 100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-4px); }} }}
.sb-title {{
    font-size: 1.25rem; font-weight: 800; margin-top: 0.2rem;
    background: linear-gradient(90deg, #FFB366, #FF8800, #FDE68A);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent !important;
}}
.sb-subtitle {{ font-size: 0.72rem; color: #CBD5E1 !important; opacity: 0.85; margin-top: 0.15rem; }}
.sb-live-pill {{
    display: inline-flex; align-items: center; gap: 0.35rem; margin-top: 0.55rem;
    padding: 0.2rem 0.65rem; border-radius: 999px; font-size: 0.68rem; font-weight: 600;
    background: rgba(16, 185, 129, 0.16); border: 1px solid rgba(16, 185, 129, 0.4);
    color: #6EE7B7 !important; -webkit-text-fill-color: #6EE7B7 !important;
}}
.sb-dot {{
    width: 7px; height: 7px; border-radius: 50%; background: #10B981;
    box-shadow: 0 0 8px #10B981; animation: pulse 1.8s infinite;
}}

/* Sidebar Pill Navigation (replaces plain radio circles cleanly in Streamlit 1.66+) */
[data-testid="stSidebar"] [data-testid="stRadioGroup"],
[data-testid="stSidebar"] .stRadio [role="radiogroup"] {{
    gap: 0.3rem !important;
    width: 100% !important;
}}
[data-testid="stSidebar"] .stRadio .react-aria-Radio {{
    width: 100% !important;
}}
[data-testid="stSidebar"] [data-testid="stRadioOption"],
[data-testid="stSidebar"] .stRadio [role="radiogroup"] label {{
    width: 100% !important;
    padding: 0.54rem 0.85rem !important;
    margin: 0 !important;
    border-radius: 12px !important;
    border: 1px solid rgba(255, 255, 255, 0.06) !important;
    background: rgba(255, 255, 255, 0.03) !important;
    cursor: pointer !important;
    transition: all 0.22s cubic-bezier(0.22, 1, 0.36, 1) !important;
}}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div {{
    gap: 0 !important;
}}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child,
[data-testid="stSidebar"] .stRadio [role="radiogroup"] label > div:first-child {{
    width: 0 !important;
    min-width: 0 !important;
    height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    border: none !important;
    overflow: hidden !important;
    opacity: 0 !important;
    pointer-events: none !important;
}}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover,
[data-testid="stSidebar"] .stRadio [role="radiogroup"] label:hover {{
    background: rgba(255, 153, 51, 0.16) !important;
    border-color: rgba(255, 153, 51, 0.36) !important;
    transform: translateX(4px);
}}
[data-testid="stSidebar"] .stRadio .react-aria-Radio[data-selected] [data-testid="stRadioOption"],
[data-testid="stSidebar"] .stRadio [role="radiogroup"] label:has(input:checked) {{
    background: linear-gradient(90deg, rgba(255, 153, 51, 0.32) 0%, rgba(245, 158, 11, 0.12) 100%) !important;
    border: 1px solid rgba(255, 153, 51, 0.65) !important;
    border-left: 4px solid #FF9933 !important;
    box-shadow: 0 4px 14px rgba(255, 153, 51, 0.20) !important;
}}
[data-testid="stSidebar"] .stRadio .react-aria-Radio[data-selected] p,
[data-testid="stSidebar"] .stRadio [role="radiogroup"] label:has(input:checked) p {{
    color: #FFFFFF !important;
    font-weight: 700 !important;
}}
[data-testid="stSidebar"] .stRadio [data-testid="stMarkdownContainer"] p {{
    font-size: 0.9rem !important;
    margin: 0 !important;
}}

/* Hero */
.hero-section {{
    background: linear-gradient(125deg, #FF5E00 0%, #FF9933 35%, #F59E0B 70%, #EA580C 100%);
    background-size: 200% 200%;
    animation: gradientShift 10s ease infinite;
    padding: 2.6rem 2rem 2.1rem; border-radius: 22px; margin-bottom: 2rem;
    color: #FFFFFF !important; text-align: center; position: relative; overflow: hidden;
    box-shadow: 0 14px 40px rgba(255,107,0,0.28);
    border-top: 4px solid rgba(255,255,255,0.45);
}}
@keyframes gradientShift {{ 0% {{ background-position: 0% 50%; }} 50% {{ background-position: 100% 50%; }} 100% {{ background-position: 0% 50%; }} }}
.hero-section::before {{
    content: ''; position: absolute; top: -50%; left: -50%; width: 200%; height: 200%;
    background: radial-gradient(circle, rgba(255,255,255,0.12) 0%, transparent 70%);
    animation: heroGlow 8s ease-in-out infinite alternate;
}}
@keyframes heroGlow {{ 0% {{ transform: translate(0,0) scale(1); }} 100% {{ transform: translate(30px,-20px) scale(1.1); }} }}
.hero-section h1 {{
    font-size: 2.8rem; font-weight: 800; margin: 0; position: relative; z-index: 1;
    color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important;
    text-shadow: 0 3px 14px rgba(124, 45, 18, 0.35);
}}
.hero-sub {{
    font-size: 1.1rem; opacity: 0.97; margin: 0.5rem 0 0.2rem; position: relative; z-index: 1;
    color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; font-weight: 500;
}}
.hero-hindi {{
    font-size: 0.95rem; opacity: 0.9; font-style: italic; position: relative; z-index: 1;
    color: #FFF7ED !important; -webkit-text-fill-color: #FFF7ED !important;
}}

/* Stats bar */
.stats-container {{ display: flex; justify-content: center; gap: 2rem; margin: 1.5rem 0 0; position: relative; z-index: 1; flex-wrap: wrap; }}
.stat-item {{ text-align: center; padding: 0.8rem 1.2rem; background: rgba(255,255,255,0.15); backdrop-filter: blur(10px); border-radius: 12px; border: 1px solid rgba(255,255,255,0.2); min-width: 110px; transition: transform 0.2s; }}
.stat-item:hover {{ transform: translateY(-2px); background: rgba(255,255,255,0.22); }}
.stat-number {{ font-size: 1.8rem; font-weight: 800; display: block; line-height: 1; }}
.stat-label {{ font-size: 0.75rem; opacity: 0.9; text-transform: uppercase; letter-spacing: 1px; margin-top: 4px; }}

/* Animated counter */
@keyframes countUp {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: translateY(0); }} }}
.stat-number {{ animation: countUp 0.8s ease-out; }}

/* Section headers */
.section-header {{ font-size: 1.3rem; font-weight: 700; color: #FF6B00; margin: 1.5rem 0 1rem; display: flex; align-items: center; gap: 0.5rem; }}
.section-header::after {{ content: ''; flex: 1; height: 2px; background: linear-gradient(90deg, #FF993380, transparent); margin-left: 0.5rem; }}

/* Feature cards */
.feature-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; margin-bottom: 2rem; }}
.feature-card {{ background: {CARD_BG}; backdrop-filter: blur(12px); border: 1px solid {BORDER_COLOR}; border-radius: 16px; padding: 1.25rem; text-align: center; transition: all 0.28s cubic-bezier(0.22, 1, 0.36, 1); color: {CARD_TEXT}; box-shadow: 0 4px 20px rgba(0,0,0,0.04); }}
.feature-card:hover {{ transform: translateY(-5px); box-shadow: 0 12px 36px rgba(255,153,51,0.18); border-color: #FF9933; }}
.feature-icon {{ font-size: 2rem; margin-bottom: 0.5rem; display: block; }}
.feature-title {{ font-size: 0.9rem; font-weight: 600; color: {CARD_TEXT}; margin-bottom: 0.3rem; }}
.feature-desc {{ font-size: 0.78rem; color: {TEXT_MUTED}; line-height: 1.4; }}

/* Category pills */
.category-container {{ display: flex; flex-wrap: wrap; gap: 0.6rem; margin-bottom: 1.5rem; }}
.cat-pill {{ display: inline-flex; align-items: center; gap: 0.4rem; padding: 0.5rem 1rem; border-radius: 25px; font-size: 0.82rem; font-weight: 500; border: 1.5px solid; transition: all 0.2s; }}
.cat-pill:hover {{ transform: scale(1.05); box-shadow: 0 4px 12px rgba(0,0,0,0.1); }}
.p-sch {{ background: #EEF2FF; border-color: #818CF8; color: #4338CA; }}
.p-pen {{ background: #FEF3C7; border-color: #F59E0B; color: #B45309; }}
.p-far {{ background: #D1FAE5; border-color: #34D399; color: #065F46; }}
.p-wom {{ background: #FCE7F3; border-color: #F472B6; color: #BE185D; }}
.p-skl {{ background: #E0E7FF; border-color: #6366F1; color: #3730A3; }}
.p-emp {{ background: #ECFDF5; border-color: #10B981; color: #047857; }}
.p-hlt {{ background: #FEE2E2; border-color: #F87171; color: #991B1B; }}
.p-hou {{ background: #FFF7ED; border-color: #FB923C; color: #9A3412; }}
.p-loan {{ background: #F0FDF4; border-color: #4ADE80; color: #166534; }}
.p-food {{ background: #FEF9C3; border-color: #FACC15; color: #854D0E; }}

/* Pipeline */
.pipeline-container {{ display: flex; align-items: center; justify-content: center; gap: 0.3rem; margin: 1rem 0 2rem; flex-wrap: wrap; }}
.pipeline-step {{ display: flex; flex-direction: column; align-items: center; padding: 0.8rem 0.6rem; border-radius: 12px; min-width: 100px; text-align: center; transition: all 0.3s; }}
.pipeline-step:hover {{ transform: translateY(-3px); }}
.step-icon {{ font-size: 1.5rem; margin-bottom: 0.3rem; }}
.step-name {{ font-size: 0.72rem; font-weight: 600; line-height: 1.2; }}
.s1 {{ background: #EEF2FF; color: #4338CA !important; }} .s1 * {{ color: #4338CA !important; }}
.s2 {{ background: #FFF7ED; color: #C2410C !important; }} .s2 * {{ color: #C2410C !important; }}
.s3 {{ background: #F0FDF4; color: #166534 !important; }} .s3 * {{ color: #166534 !important; }}
.s4 {{ background: #FDF2F8; color: #BE185D !important; }} .s4 * {{ color: #BE185D !important; }}
.s5 {{ background: #FFFBEB; color: #92400E !important; }} .s5 * {{ color: #92400E !important; }}
.p-arrow {{ font-size: 1.2rem; color: #D1D5DB; }}

/* Buttons — theme-aware */
.stButton > button {{
    background: {"linear-gradient(135deg, #FFFAF5, #FFF3E0)" if not dm else "linear-gradient(135deg, rgba(38, 44, 68, 0.92), rgba(28, 33, 52, 0.92))"} !important;
    color: {"#C2410C" if not dm else "#FFB366"} !important;
    border: 1.5px solid {"#FFCC80" if not dm else "rgba(255, 153, 51, 0.35)"} !important; border-radius: 14px !important;
    padding: 0.8rem 1rem !important; font-size: 0.85rem !important; font-weight: 500 !important;
    transition: all 0.25s ease !important; text-align: left !important; line-height: 1.4 !important; min-height: 55px !important;
}}
.stButton > button:hover {{
    background: linear-gradient(135deg, #FF9933, #F5A623) !important; color: white !important;
    border-color: #FF9933 !important; transform: translateY(-2px) !important;
    box-shadow: 0 6px 20px rgba(255,153,51,0.28) !important;
}}
.stButton > button:hover * {{ color: white !important; }}

/* Chat animation */
[data-testid="stChatMessage"] {{ border-radius: 16px !important; margin-bottom: 0.5rem !important; animation: fadeInUp 0.4s ease; }}
@keyframes fadeInUp {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: translateY(0); }} }}

/* Badges */
.badge-v {{ background: linear-gradient(135deg, #10B981, #059669); color: white; padding: 4px 12px; border-radius: 20px; font-size: 0.72rem; font-weight: 700; display: inline-block; margin: 3px 0; letter-spacing: 0.5px; }}
.badge-r {{ background: linear-gradient(135deg, #F59E0B, #D97706); color: white; padding: 4px 12px; border-radius: 20px; font-size: 0.72rem; font-weight: 700; display: inline-block; margin: 3px 0; letter-spacing: 0.5px; }}
.badge-u {{ background: linear-gradient(135deg, #EF4444, #DC2626); color: white; padding: 4px 12px; border-radius: 20px; font-size: 0.72rem; font-weight: 700; display: inline-block; margin: 3px 0; letter-spacing: 0.5px; }}

/* Trace */
.trace-item {{ background: rgba(255,153,51,0.08); border-left: 3px solid #FF9933; padding: 0.6rem 0.8rem; margin: 0.4rem 0; border-radius: 0 10px 10px 0; font-size: 0.78rem; line-height: 1.4; transition: all 0.2s; }}
.trace-item:hover {{ background: rgba(255,153,51,0.15); padding-left: 1rem; }}

/* Confidence ring */
.conf-ring {{ width: 100px; height: 100px; border-radius: 50%; display: flex; align-items: center; justify-content: center; flex-direction: column; margin: 1rem auto; }}
.conf-val {{ font-size: 1.8rem; font-weight: 800; line-height: 1; }}
.conf-lbl {{ font-size: 0.65rem; text-transform: uppercase; letter-spacing: 1px; opacity: 0.8; }}

/* Sidebar card */
.sb-card {{ background: rgba(255,255,255,0.05); border: 1px solid rgba(255,153,51,0.15); border-radius: 12px; padding: 0.8rem; margin: 0.5rem 0; }}
.sb-card h4 {{ color: #FFB366 !important; font-size: 0.85rem; margin: 0 0 0.4rem; }}
.sb-card p {{ font-size: 0.78rem; opacity: 0.8; margin: 0; line-height: 1.5; }}

/* Profile badges in sidebar */
.profile-badge {{
    display: inline-block; padding: 3px 10px; border-radius: 12px; font-size: 0.75rem;
    font-weight: 600; margin: 2px 3px; background: rgba(255,153,51,0.2) !important;
    color: #FFB366 !important; border: 1px solid rgba(255,153,51,0.35);
}}
.profile-summary {{ background: rgba(255,255,255,0.04); border: 1px solid rgba(255,153,51,0.12); border-radius: 10px; padding: 0.6rem; margin: 0.3rem 0 0.5rem; }}

/* Scheme cards — force light/themed bg */
.scheme-card {{ background: {CARD_BG} !important; backdrop-filter: blur(12px); border: 1px solid {BORDER_COLOR}; border-radius: 16px; padding: 1.2rem; margin-bottom: 1rem; transition: all 0.28s cubic-bezier(0.22, 1, 0.36, 1); color: {CARD_TEXT} !important; box-shadow: 0 4px 18px rgba(0,0,0,0.04); }}
.scheme-card:hover {{ transform: translateY(-2px); box-shadow: 0 10px 30px rgba(255,153,51,0.16); border-color: #FF9933; }}
.scheme-card * {{ color: {CARD_TEXT} !important; }}
.scheme-name {{ font-size: 1.05rem; font-weight: 700; color: #C2410C !important; margin-bottom: 0.4rem; }}
.scheme-meta {{ font-size: 0.78rem; color: {TEXT_MUTED} !important; margin-bottom: 0.5rem; }}
.scheme-tag {{ display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 0.7rem; font-weight: 600; margin-right: 4px; }}

/* Agent info cards */
.agent-card {{ background: {CARD_BG} !important; border-radius: 0 12px 12px 0; padding: 1rem 1.2rem; margin: 0.8rem 0; color: {CARD_TEXT} !important; }}
.agent-card * {{ color: {CARD_TEXT} !important; }}
.agent-card .agent-name {{ font-weight: 700; font-size: 1rem; margin-bottom: 0.3rem; }}
.agent-card .agent-desc {{ font-size: 0.88rem; line-height: 1.5; }}

/* Tech cards */
.tech-card {{ text-align: center; padding: 1rem; background: {CARD_BG} !important; border-radius: 12px; border: 1px solid {BORDER_COLOR}; color: {CARD_TEXT} !important; }}
.tech-card * {{ color: {CARD_TEXT} !important; }}

/* Feature cards — force colors */
.feature-card, .feature-card * {{ color: {CARD_TEXT} !important; }}
.feature-desc {{ color: {TEXT_MUTED} !important; }}

/* All custom HTML content */
.setu-content {{ background: {CARD_BG} !important; color: {CARD_TEXT} !important; border-radius: 12px; padding: 1rem; margin: 0.5rem 0; }}
.setu-content * {{ color: {CARD_TEXT} !important; }}

/* Pipeline steps */
.pipeline-step, .pipeline-step * {{ color: inherit !important; }}

/* Animated pipeline progress */
.progress-pipeline {{ display: flex; align-items: center; justify-content: center; gap: 0.5rem; margin: 1rem 0; }}
.prog-step {{ padding: 0.5rem 0.8rem; border-radius: 10px; font-size: 0.75rem; font-weight: 600; text-align: center; min-width: 80px; transition: all 0.3s; }}
.prog-active {{ background: #FF9933; color: white !important; animation: pulse 1.5s infinite; box-shadow: 0 0 20px rgba(255,153,51,0.4); }}
.prog-done {{ background: #10B981; color: white !important; }}
.prog-wait {{ background: #E5E7EB; color: #9CA3AF !important; }}
@keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.7; }} }}
.prog-arrow {{ color: #D1D5DB; font-size: 0.9rem; }}

/* Footer */
.setu-footer {{ text-align: center; padding: 1.5rem; margin-top: 2rem; border-top: 1px solid rgba(255,153,51,0.15); font-size: 0.75rem; color: {TEXT_MUTED}; }}

/* Success stories carousel */
.story-card {{ background: linear-gradient(135deg, {CARD_BG}, {'#2a2a3e' if dm else '#FFF3E0'}); border: 1px solid {BORDER_COLOR}; border-radius: 16px; padding: 1.5rem; margin: 0.5rem; text-align: center; transition: all 0.3s; color: {CARD_TEXT}; }}
.story-card:hover {{ transform: translateY(-3px); box-shadow: 0 8px 30px rgba(255,153,51,0.15); }}
.story-quote {{ font-size: 0.95rem; font-style: italic; line-height: 1.6; margin-bottom: 0.8rem; color: {CARD_TEXT}; }}
.story-name {{ font-size: 0.85rem; font-weight: 700; color: #FF9933; }}
.story-impact {{ font-size: 0.78rem; color: {TEXT_MUTED}; margin-top: 0.3rem; }}

/* Comparison table */
.compare-table {{ width: 100%; border-collapse: collapse; border-radius: 12px; overflow: hidden; }}
.compare-table th {{ background: linear-gradient(135deg, #FF9933, #F5A623); color: white; padding: 0.8rem; font-size: 0.85rem; text-align: left; }}
.compare-table td {{ padding: 0.8rem; border-bottom: 1px solid {BORDER_COLOR}; font-size: 0.85rem; color: {CARD_TEXT}; background: {CARD_BG}; }}
.compare-table tr:hover td {{ background: {BG_CARD_HOVER}; }}

/* Helpline cards */
.helpline-card {{ background: {CARD_BG}; border: 1px solid {BORDER_COLOR}; border-radius: 12px; padding: 1rem; margin: 0.5rem 0; display: flex; align-items: center; gap: 1rem; transition: all 0.2s; }}
.helpline-card:hover {{ border-color: #FF9933; box-shadow: 0 4px 16px rgba(255,153,51,0.1); }}
.helpline-number {{ font-size: 1.3rem; font-weight: 800; color: #FF9933; }}
.helpline-name {{ font-size: 0.9rem; font-weight: 600; color: {CARD_TEXT}; }}
.helpline-desc {{ font-size: 0.78rem; color: {TEXT_MUTED}; }}

/* Feedback buttons */
.feedback-btn {{ display: inline-flex; align-items: center; gap: 0.3rem; padding: 0.4rem 1rem; border-radius: 20px; font-size: 0.8rem; cursor: pointer; transition: all 0.2s; border: 1px solid {BORDER_COLOR}; background: {CARD_BG}; color: {CARD_TEXT}; }}
.feedback-btn:hover {{ transform: scale(1.1); }}

/* Scheme chat card */
.chat-scheme-card {{ background: {CARD_BG}; border-left: 4px solid #FF9933; border-radius: 0 12px 12px 0; padding: 1rem; margin: 0.5rem 0; }}
.chat-scheme-card * {{ color: {CARD_TEXT}; }}

/* Profile badge — override */
.profile-badge {{ background: linear-gradient(135deg, #FF9933, #F5A623); color: white !important; padding: 0.4rem 1rem; border-radius: 20px; font-size: 0.8rem; font-weight: 600; display: inline-block; margin: 2px; }}

/* Skeleton loading */
@keyframes shimmer {{
    0% {{ background-position: -200px 0; }}
    100% {{ background-position: calc(200px + 100%) 0; }}
}}
.skeleton {{
    background: linear-gradient(90deg, {'#2a2a3e' if dm else '#f0f0f0'} 25%, {'#3a3a4e' if dm else '#e0e0e0'} 50%, {'#2a2a3e' if dm else '#f0f0f0'} 75%);
    background-size: 200px 100%;
    animation: shimmer 1.5s infinite;
    border-radius: 8px; height: 20px; margin: 8px 0;
}}
.skeleton-title {{ height: 28px; width: 60%; }}
.skeleton-text {{ height: 16px; width: 90%; }}
.skeleton-short {{ height: 16px; width: 40%; }}

@media (max-width: 768px) {{
    .hero-section h1 {{ font-size: 1.8rem; }}
    .stats-container {{ gap: 0.5rem; }}
    .stat-item {{ min-width: 75px; padding: 0.5rem; }}
    .stat-number {{ font-size: 1.3rem; }}
    .feature-grid {{ grid-template-columns: 1fr; }}
    .scheme-card {{ padding: 0.8rem; }}
    .helpline-card {{ flex-direction: column; text-align: center; padding: 0.8rem; }}
    .pipeline-container {{ flex-direction: column; gap: 0.5rem; }}
    .p-arrow {{ transform: rotate(90deg); }}
    /* Better touch targets */
    .stButton > button {{ min-height: 48px !important; font-size: 0.9rem !important; }}
    [data-testid="stChatInput"] input {{ font-size: 16px !important; /* prevents iOS zoom */ }}
}}

/* Smooth dark mode transition */
.stApp, .stApp * {{ transition: background-color 0.3s ease, color 0.2s ease, border-color 0.3s ease; }}

/* Collapsible details styling */
details summary {{ cursor: pointer; user-select: none; }}
details summary:hover {{ opacity: 0.85; }}
details[open] summary {{ margin-bottom: 0.3rem; }}

/* Elevated, high-contrast input widgets across all pages */
[data-testid="stWidgetLabel"] p {{
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    color: {TEXT_PRIMARY} !important;
}}
[data-baseweb="select"] > div,
[data-baseweb="input"] > div,
[data-baseweb="base-input"],
[data-testid="stTextInputRootElement"],
[data-testid="stMultiSelect"] .react-aria-Group,
[data-testid="stMultiSelect"] [role="group"]:not([aria-label="Selected values"]),
[data-testid="stSelectbox"] .react-aria-Group,
[data-testid="stSelectbox"] [role="group"],
[data-testid="stNumberInput"] > div > div,
[data-testid="stTextInput"] > div > div,
[data-testid="stTextArea"] textarea {{
    background-color: {"#FFFDF9" if not dm else "#182035"} !important;
    color: {TEXT_PRIMARY} !important;
    border: 1.5px solid {"rgba(255, 138, 0, 0.50)" if not dm else "rgba(255, 153, 51, 0.42)"} !important;
    border-radius: 12px !important;
    box-shadow: {"0 3px 12px rgba(255, 138, 0, 0.09)" if not dm else "0 3px 12px rgba(0, 0, 0, 0.28)"} !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}}
[data-baseweb="select"] > div:hover,
[data-baseweb="input"] > div:hover,
[data-baseweb="base-input"]:hover,
[data-testid="stTextInputRootElement"]:hover,
[data-testid="stMultiSelect"] .react-aria-Group:hover,
[data-testid="stSelectbox"] .react-aria-Group:hover,
[data-testid="stNumberInput"] > div > div:hover,
[data-testid="stTextInput"] > div > div:hover,
[data-testid="stTextArea"] textarea:hover {{
    border-color: #FF8800 !important;
    box-shadow: 0 4px 16px rgba(255, 138, 0, 0.20) !important;
}}
[data-baseweb="select"] > div:focus-within,
[data-baseweb="input"] > div:focus-within,
[data-baseweb="base-input"]:focus-within,
[data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stMultiSelect"] .react-aria-Group[data-focus-within],
[data-testid="stMultiSelect"] .react-aria-Group:focus-within,
[data-testid="stSelectbox"] .react-aria-Group[data-focus-within],
[data-testid="stSelectbox"] .react-aria-Group:focus-within,
[data-testid="stNumberInput"] > div > div:focus-within,
[data-testid="stTextInput"] > div > div:focus-within,
[data-testid="stTextArea"] textarea:focus {{
    border-color: #FF6B00 !important;
    box-shadow: 0 0 0 3px rgba(255, 107, 0, 0.22) !important;
}}
[data-baseweb="select"] span,
[data-baseweb="select"] input,
[data-baseweb="input"] input,
[data-testid="stMultiSelect"] input,
[data-testid="stSelectbox"] input,
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input {{
    color: {TEXT_PRIMARY} !important;
    -webkit-text-fill-color: {TEXT_PRIMARY} !important;
}}
[data-baseweb="select"] svg,
[data-testid="stMultiSelect"] svg,
[data-testid="stSelectbox"] svg {{
    fill: {"#FF6B00" if not dm else "#FFB366"} !important;
    color: {"#FF6B00" if not dm else "#FFB366"} !important;
}}
[data-testid="stMultiSelect"] [data-tag] {{
    background: linear-gradient(135deg, #FF9933, #EA580C) !important;
    color: #FFFFFF !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}}
[data-testid="stMultiSelect"] [data-tag] *,
[data-testid="stMultiSelect"] [data-tag] svg {{
    color: #FFFFFF !important;
    fill: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}}
[data-testid="stChatInput"] > div {{
    background-color: {INPUT_BG} !important;
    border: 1.5px solid {"rgba(255, 138, 0, 0.5)" if not dm else "rgba(255, 153, 51, 0.4)"} !important;
    border-radius: 16px !important;
    box-shadow: 0 4px 18px rgba(255, 138, 0, 0.10) !important;
}}
[data-testid="stVerticalBlockBorderWrapper"] {{
    background: {CARD_BG} !important;
    backdrop-filter: blur(12px);
    border: 1px solid {BORDER_COLOR} !important;
    border-radius: 16px !important;
    padding: 0.85rem 1rem !important;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.04) !important;
}}

/* Glassmorphic Metric Cards (Impact Dashboard & Database Stats) */
[data-testid="stMetric"] {{
    background: {CARD_BG} !important;
    backdrop-filter: blur(12px);
    border: 1px solid {BORDER_COLOR} !important;
    border-radius: 16px !important;
    padding: 1rem 1.15rem !important;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.04) !important;
    transition: transform 0.25s ease, border-color 0.25s ease, box-shadow 0.25s ease !important;
}}
[data-testid="stMetric"]:hover {{
    transform: translateY(-3px);
    border-color: #FF9933 !important;
    box-shadow: 0 10px 28px rgba(255, 153, 51, 0.16) !important;
}}
[data-testid="stMetricLabel"] p {{
    color: {TEXT_MUTED} !important;
    font-weight: 600 !important;
    font-size: 0.82rem !important;
}}
[data-testid="stMetricValue"] {{
    color: {TEXT_PRIMARY} !important;
    font-weight: 800 !important;
}}

/* Enforce crisp bright text & sleek controls inside dark Sidebar (fixes camouflaged Dark Mode label) */
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
[data-testid="stSidebar"] [data-testid="stCheckbox"] p,
[data-testid="stSidebar"] [data-testid="stCheckbox"] span,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] label p,
[data-testid="stSidebar"] label span {{
    color: #F8FAFC !important;
    -webkit-text-fill-color: #F8FAFC !important;
    font-weight: 600 !important;
}}
[data-testid="stSidebar"] [data-testid="stCheckbox"] {{
    background: rgba(255, 255, 255, 0.05) !important;
    border: 1px solid rgba(255, 153, 51, 0.22) !important;
    border-radius: 12px !important;
    padding: 0.5rem 0.75rem !important;
}}
[data-testid="stSidebar"] .stButton > button {{
    background: rgba(255, 153, 51, 0.14) !important;
    color: #FFB366 !important;
    border: 1px solid rgba(255, 153, 51, 0.35) !important;
    min-height: 40px !important;
    padding: 0.45rem 0.8rem !important;
}}
[data-testid="stSidebar"] .stButton > button * {{
    color: #FFB366 !important;
}}
</style>
<div class="ambient-orb ambient-orb-1"></div>
<div class="ambient-orb ambient-orb-2"></div>
""", unsafe_allow_html=True)


# ===== SESSION STATE =====
_persisted_stats = load_stats()
defaults = {
    "messages": [], "agent_trace": [], "verification_data": None,
    "user_profile": {},
    "conversation_history": [],  # Multi-turn memory
    "schemes_discussed": [],  # Track discussed schemes
    "feedback": _persisted_stats["feedback"],  # Message feedback (idx: "up"/"down")
    "users_helped": _persisted_stats["users_helped"],  # Persisted impact counter
    "total_benefits": _persisted_stats["total_benefits"],  # Persisted benefits found
    "compare_schemes": [],  # Schemes selected for comparison
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ===== HELPER: Format response with rich scheme cards =====
def format_response_with_cards(response_text, scheme_db, dm_mode=False):
    """
    Post-process the AI response to inject rich HTML scheme cards
    for any scheme names mentioned in the response.
    """
    card_bg = "#1e1e2e" if dm_mode else "#FFFAF5"
    card_text = "#E8E0D8" if dm_mode else "#2D1B00"
    muted = "#707080" if dm_mode else "#8B7355"
    detail_bg = "#2a2a3e" if dm_mode else "#FFF7ED"

    matched = []
    for s in scheme_db:
        name_lower = s["name"].lower()
        # Match scheme name or significant keywords
        keywords = [w for w in name_lower.split() if len(w) > 3][:3]
        if name_lower in response_text.lower() or \
           (len(keywords) >= 2 and all(k in response_text.lower() for k in keywords)):
            matched.append(s)

    if not matched:
        return response_text, []

    # Append scheme cards after the response
    cards_html = '\n\n---\n\n'
    for s in matched[:6]:  # Max 6 cards
        color = CAT_COLORS.get(s["cat"], "#666")
        income = f"₹{s['income_limit']:,}/yr" if s.get("income_limit") else "No limit"
        helpline_html = f"📞 {s.get('helpline', '')}" if s.get('helpline') else ""

        cards_html += f"""<div style="background:{card_bg};border-left:4px solid {color};border-radius:0 12px 12px 0;padding:1rem;margin:0.5rem 0;color:{card_text};">
<div style="font-weight:700;font-size:1rem;color:#C2410C;">{s['icon']} {s['name']}</div>
<div style="font-size:0.78rem;color:{muted};margin:0.3rem 0;">{s['level']} • {s['cat']} • {s['group']} • 💵 {income}</div>
<div style="font-size:0.88rem;margin:0.3rem 0;">💰 <b>Benefits:</b> {s['benefits']}</div>
<details style="margin-top:0.5rem;">
<summary style="font-size:0.82rem;cursor:pointer;color:#FF9933;font-weight:600;">📄 Documents & How to Apply</summary>
<div style="font-size:0.82rem;margin-top:0.3rem;padding:0.5rem;background:{detail_bg};border-radius:8px;">
<b>Documents:</b> {s.get('documents', 'Check portal')}<br/>
<b>Deadline:</b> {s.get('deadline', 'Check portal')}<br/>
{f'<b>Helpline:</b> {helpline_html}' if helpline_html else ''}
</div>
</details>
<div style="font-size:0.78rem;margin-top:0.3rem;"><a href="{s['url']}" target="_blank" style="color:#3B82F6;">🔗 Official Portal</a></div>
</div>\n"""

    return response_text + cards_html, matched


# ===== HELPER: Resolve multi-turn references =====
def resolve_references(user_input, messages, profile, schemes_discussed):
    """
    Resolve conversational references like 'tell me more', 'what about sister',
    'the first scheme', etc. Returns enhanced query.
    """
    lower = user_input.lower().strip()
    additions = []

    # "Tell me more" / "more details" / "explain" references
    more_patterns = ["tell me more", "more details", "explain more", "aur batao", "aur jankari", "और बताओ", "विस्तार से"]
    if any(p in lower for p in more_patterns):
        if schemes_discussed:
            additions.append(f"[User wants more details about previously discussed schemes: {', '.join(schemes_discussed[-3:])}]")

    # "First scheme" / "second scheme" references
    ordinal_map = {"first": 0, "second": 1, "third": 2, "1st": 0, "2nd": 1, "3rd": 2,
                   "पहली": 0, "दूसरी": 1, "तीसरी": 2}
    for word, idx in ordinal_map.items():
        if word in lower and ("scheme" in lower or "yojana" in lower or "योजना" in lower):
            if idx < len(schemes_discussed):
                additions.append(f"[User is referring to: {schemes_discussed[idx]}]")
            break

    # "For my sister/brother/mother/father/wife/husband"
    family_map = {
        "sister": "female family member", "brother": "male family member",
        "mother": "female, senior citizen", "father": "male, senior citizen",
        "wife": "female, married", "husband": "male, married",
        "daughter": "female, minor", "son": "male, minor",
        "बहन": "female family member", "भाई": "male family member",
        "माँ": "female, senior citizen", "पिता": "male, senior citizen",
        "बेटी": "female, minor", "बेटा": "male, minor",
    }
    for relative, desc in family_map.items():
        if relative in lower:
            additions.append(f"[User asking for a {desc} ({relative}) — use same profile context but adjust for {desc}]")
            break

    if additions:
        return user_input + "\n\n" + "\n".join(additions)
    return user_input


# ===== SIDEBAR =====
with st.sidebar:
    st.markdown(f"""<div class="sb-brand">
        <span class="sb-logo">🌉</span>
        <div class="sb-title">SETU — सेतु</div>
        <div class="sb-subtitle">AI-Powered Scheme Discovery</div>
        <div class="sb-live-pill"><span class="sb-dot"></span> {len(SCHEME_DB)} Schemes Ready</div>
    </div>""", unsafe_allow_html=True)

    st.divider()

    # Navigation
    PAGES = ["🏠 Home", "💬 Chat", "🔍 Explore Schemes", "⚖️ Compare Schemes", "✅ Eligibility Check", "📄 Document Checklist", "📅 Deadlines", "📞 Helplines & CSC", "ℹ️ How It Works"]
    if "_goto" in st.session_state:
        st.session_state.nav_page = st.session_state._goto
        del st.session_state._goto

    st.markdown("### 🧭 Navigate")
    page = st.radio("", PAGES, key="nav_page", label_visibility="collapsed")

    st.divider()

    # Dark mode toggle
    st.markdown("### ⚙️ Settings")
    if st.toggle("🌙 Dark Mode", value=st.session_state.dark_mode, key="dm_toggle"):
        if not st.session_state.dark_mode:
            st.session_state.dark_mode = True
            st.rerun()
    else:
        if st.session_state.dark_mode:
            st.session_state.dark_mode = False
            st.rerun()

    st.divider()

    # User Profile Summary
    if st.session_state.user_profile:
        st.markdown("### 👤 Your Profile")
        p = st.session_state.user_profile
        badges = []
        if p.get("category"): badges.append(p["category"])
        if p.get("state"): badges.append(p["state"])
        if p.get("income"): badges.append(f"₹ {p['income']}")
        if p.get("education"): badges.append(p["education"])
        if p.get("gender"): badges.append(p["gender"])
        if p.get("age"): badges.append(f"Age: {p['age']}")
        badge_style = "display:inline-block;padding:3px 10px;border-radius:12px;font-size:0.75rem;font-weight:600;margin:2px 3px;background:rgba(255,153,51,0.25);color:#FFB366;border:1px solid rgba(255,153,51,0.4);"
        badges_html = " ".join(f'<span style="{badge_style}">{b}</span>' for b in badges)
        box_style = "background:rgba(255,255,255,0.04);border:1px solid rgba(255,153,51,0.15);border-radius:10px;padding:0.6rem;margin:0.3rem 0 0.5rem;"
        st.markdown(f'<div style="{box_style}">{badges_html}</div>', unsafe_allow_html=True)
        if st.button("🗑️ Clear Profile", key="clear_profile"):
            st.session_state.user_profile = {}
            st.rerun()

    st.divider()

    # Agent Trace
    if st.session_state.agent_trace:
        st.markdown("### 🔍 Agent Trace")
        icons = {"Language": "🌐", "Eligibility": "📋", "Verification": "✅",
                 "Opportunity": "💼", "Planner": "📝", "Orchestrator": "🔄"}
        for t in st.session_state.agent_trace:
            ic = "⚙️"
            for k, v in icons.items():
                if k in t: ic = v; break
            st.markdown(f'<div class="trace-item">{ic} {t}</div>', unsafe_allow_html=True)
        st.divider()

    # Verification
    if st.session_state.verification_data:
        st.markdown("### 🛡️ Verification")
        verif = st.session_state.verification_data
        conf = verif.get("overall_confidence", 0)
        c = "#10B981" if conf >= 0.7 else "#F59E0B" if conf >= 0.4 else "#EF4444"
        st.markdown(f"""<div class="conf-ring" style="background:rgba({','.join(str(int(c.lstrip('#')[i:i+2],16)) for i in (0,2,4))},0.15); border:3px solid {c};">
            <span class="conf-val" style="color:{c};">{conf:.0%}</span><span class="conf-lbl">Confidence</span></div>""", unsafe_allow_html=True)
        for d in verif.get("details", []):
            v = d.get("verdict", "")
            bc = {"VERIFIED": "badge-v", "NEEDS_REVIEW": "badge-r", "UNVERIFIED": "badge-u"}.get(v, "badge-r")
            sn = d.get("scheme", "")[:40]
            st.markdown(f'<span class="{bc}">{v}</span> <span style="font-size:0.75rem;opacity:0.8;">{sn}</span>', unsafe_allow_html=True)
        st.divider()

    # About
    st.markdown(f"""<div class="sb-card">
        <div style="font-size:0.72rem;font-weight:700;color:#FFB366!important;letter-spacing:0.6px;text-transform:uppercase;margin-bottom:0.45rem;">⚡ Powered By</div>
        <div style="font-size:0.76rem;line-height:1.6;color:#E2E8F0!important;">
            🤖 <b>{ACTIVE_MODEL}</b> (Groq)<br/>
            📚 <b>{len(SCHEME_DB)} schemes</b> • ✅ <b>Cited claims</b><br/>
            🌐 <b>Hindi + English</b> • 🏛️ <b>SDG 1,4,8,10</b>
        </div>
    </div>""", unsafe_allow_html=True)


# ===== PAGE: HOME =====
if page == "🏠 Home":
    st.markdown(f"""<div class="hero-section">
        <h1>🌉 SETU — सेतु</h1>
        <p class="hero-sub">AI Bridge to Your Rights, Schemes & Opportunities</p>
        <p class="hero-hindi">अपने अधिकारों, योजनाओं और अवसरों तक AI पुल</p>
        <div class="stats-container">
            <div class="stat-item"><span class="stat-number">{len(SCHEME_DB)}</span><span class="stat-label">Schemes</span></div>
            <div class="stat-item"><span class="stat-number">5</span><span class="stat-label">AI Agents</span></div>
            <div class="stat-item"><span class="stat-number">5</span><span class="stat-label">States</span></div>
            <div class="stat-item"><span class="stat-number">2</span><span class="stat-label">Languages</span></div>
            <div class="stat-item"><span class="stat-number">100%</span><span class="stat-label">Cited</span></div>
        </div></div>""", unsafe_allow_html=True)

    # Live Impact Stats
    st.markdown('<div class="section-header">📊 Impact Dashboard</div>', unsafe_allow_html=True)
    ic1, ic2, ic3, ic4 = st.columns(4)
    ic1.metric("👥 Users Helped", f"{st.session_state.users_helped:,}")
    ic2.metric("💰 Benefits Found", f"₹{st.session_state.total_benefits/100000:.1f}L")
    ic3.metric("📋 Schemes Covered", len(SCHEME_DB))
    ic4.metric("🏛️ States Covered", len(set(s["level"] for s in SCHEME_DB)))

    # Success Stories
    st.markdown('<div class="section-header">🌟 Success Stories</div>', unsafe_allow_html=True)
    story_cols = st.columns(len(SUCCESS_STORIES))
    for col, story in zip(story_cols, SUCCESS_STORIES):
        col.markdown(f"""<div class="story-card">
            <div style="font-size:2.5rem;">{story['emoji']}</div>
            <div class="story-quote">"{story['story']}"</div>
            <div class="story-name">{story['name']}</div>
            <div class="story-impact">🎯 {story['impact']}</div>
        </div>""", unsafe_allow_html=True)

    # Features
    st.markdown('<div class="section-header">✨ What SETU Can Do</div>', unsafe_allow_html=True)
    st.markdown(f"""<div class="feature-grid">
        <div class="feature-card"><span class="feature-icon">🎓</span><div class="feature-title">Find Scholarships</div><div class="feature-desc">SC, ST, OBC, Minority — national & state</div></div>
        <div class="feature-card"><span class="feature-icon">🏥</span><div class="feature-title">Health Schemes</div><div class="feature-desc">Ayushman Bharat, Chiranjeevi — ₹5-25L cover</div></div>
        <div class="feature-card"><span class="feature-icon">🏠</span><div class="feature-title">Housing & Loans</div><div class="feature-desc">PM Awas, MUDRA, Stand-Up India loans</div></div>
        <div class="feature-card"><span class="feature-icon">🛡️</span><div class="feature-title">Verify Claims</div><div class="feature-desc">Every recommendation checked against sources</div></div>
        <div class="feature-card"><span class="feature-icon">📋</span><div class="feature-title">Action Plans</div><div class="feature-desc">Step-by-step with documents & draft messages</div></div>
        <div class="feature-card"><span class="feature-icon">⚖️</span><div class="feature-title">Compare Schemes</div><div class="feature-desc">Side-by-side comparison of 2-3 schemes</div></div>
        <div class="feature-card"><span class="feature-icon">🎤</span><div class="feature-title">Voice Input</div><div class="feature-desc">Speak in Hindi or English — no typing needed</div></div>
        <div class="feature-card"><span class="feature-icon">📞</span><div class="feature-title">Helplines & CSC</div><div class="feature-desc">Toll-free numbers + CSC center locator</div></div>
        <div class="feature-card"><span class="feature-icon">📥</span><div class="feature-title">Export Chat</div><div class="feature-desc">Download as text or share via WhatsApp</div></div>
    </div>""", unsafe_allow_html=True)

    # Categories (expanded)
    st.markdown('<div class="section-header">📂 Scheme Categories</div>', unsafe_allow_html=True)
    st.markdown("""<div class="category-container">
        <span class="cat-pill p-sch">🎓 Scholarships</span><span class="cat-pill p-hlt">🏥 Health Insurance</span>
        <span class="cat-pill p-hou">🏠 Housing</span><span class="cat-pill p-loan">💰 Micro Loans</span>
        <span class="cat-pill p-far">🌾 Agriculture</span><span class="cat-pill p-emp">👷 Employment</span>
        <span class="cat-pill p-wom">👩 Women Welfare</span><span class="cat-pill p-wom">🤱 Maternity</span>
        <span class="cat-pill p-pen">👴 Pension</span><span class="cat-pill p-food">🍚 Food Security</span>
        <span class="cat-pill p-skl">💻 Skill Training</span><span class="cat-pill p-wom">👧 Girl Child</span>
    </div>""", unsafe_allow_html=True)

    # Quick Persona Finder
    st.markdown('<div class="section-header">🎯 Quick Scheme Finder — Who Are You?</div>', unsafe_allow_html=True)
    p_cols = st.columns(5)
    personas = [
        ("🎓 Student", "I am a college/school student looking for scholarships and education loans."),
        ("🌾 Farmer", "I am a farmer with agricultural land. What schemes and crop insurance can I get?"),
        ("👩 Woman / Mother", "What government schemes are available for women, maternity, or girl child?"),
        ("🔨 Artisan / Business", "I want a small business loan or artisan skill training support."),
        ("🏥 Health / BPL", "My family has low income. What health insurance, housing, and ration schemes exist?"),
    ]
    for idx, (col, (label, prompt_q)) in enumerate(zip(p_cols, personas)):
        if col.button(label, use_container_width=True, key=f"persona_{idx}"):
            st.session_state.pending_query = prompt_q
            st.session_state._goto = "💬 Chat"
            st.rerun()

    # Quick actions
    st.markdown('<div class="section-header">🚀 Get Started</div>', unsafe_allow_html=True)
    c1, c2, c3, c4, c5 = st.columns(5)
    if c1.button("💬 Start Chatting", use_container_width=True, key="go_chat"):
        st.session_state._goto = "💬 Chat"; st.rerun()
    if c2.button("🔍 Browse Schemes", use_container_width=True, key="go_explore"):
        st.session_state._goto = "🔍 Explore Schemes"; st.rerun()
    if c3.button("⚖️ Compare Schemes", use_container_width=True, key="go_compare"):
        st.session_state._goto = "⚖️ Compare Schemes"; st.rerun()
    if c4.button("📅 Deadlines", use_container_width=True, key="go_deadlines"):
        st.session_state._goto = "📅 Deadlines"; st.rerun()
    if c5.button("📞 Helplines", use_container_width=True, key="go_help"):
        st.session_state._goto = "📞 Helplines & CSC"; st.rerun()

    st.markdown(f"""<div class="setu-footer">🌉 SETU — <em>Building bridges to rights and opportunities</em><br/>
        Powered by <b>{ACTIVE_MODEL} via Groq</b> • <b>LangGraph</b> • <b>ChromaDB</b> |
        SDG 1 • SDG 4 • SDG 8 • SDG 10</div>""", unsafe_allow_html=True)


# ===== PAGE: CHAT =====
elif page == "💬 Chat":
    ch_col1, ch_col2 = st.columns([5, 1])
    ch_col1.markdown("## 💬 Chat with SETU")
    if st.session_state.messages:
        if ch_col2.button("🗑️ Clear Chat", key="clear_chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.agent_trace = []
            st.session_state.verification_data = None
            st.session_state.schemes_discussed = []
            st.rerun()

    # User Profile Form (collapsible)
    with st.expander("👤 **Set Your Profile** (optional — helps get better results)", expanded=not bool(st.session_state.user_profile)):
        pc1, pc2 = st.columns(2)
        cat = pc1.selectbox("Category / जाति", ["", "SC", "ST", "OBC", "MBC", "EWS", "Minority", "General"],
                            index=["", "SC", "ST", "OBC", "MBC", "EWS", "Minority", "General"].index(st.session_state.user_profile.get("category", "")))
        state = pc2.selectbox("State / राज्य", ["", "Rajasthan", "Uttar Pradesh", "Madhya Pradesh", "Bihar", "Maharashtra", "Other"],
                              index=0)
        pc3, pc4 = st.columns(2)
        income = pc3.selectbox("Annual Family Income", ["", "Below 1 Lakh", "1-2.5 Lakh", "2.5-5 Lakh", "5-8 Lakh", "Above 8 Lakh"])
        education = pc4.selectbox("Education Level", ["", "Below 10th", "10th Pass", "12th Pass", "Graduate", "Post-Graduate"])
        pc5, pc6 = st.columns(2)
        gender = pc5.selectbox("Gender", ["", "Male", "Female", "Other"])
        age = pc6.number_input("Age", min_value=0, max_value=100, value=0, step=1)

        if st.button("💾 Save Profile", key="save_profile"):
            profile = {}
            if cat: profile["category"] = cat
            if state: profile["state"] = state
            if income: profile["income"] = income
            if education: profile["education"] = education
            if gender: profile["gender"] = gender
            if age > 0: profile["age"] = str(age)
            st.session_state.user_profile = profile
            st.success("✅ Profile saved! It will be used for all your queries.")
            st.rerun()

    # Voice input
    with st.expander("🎤 **Voice Input** (speak in Hindi or English)", expanded=False):
        st.markdown(f"""
        <div style="background:{CARD_BG}; padding:1rem; border-radius:12px; border:1px solid {BORDER_COLOR}; color:{CARD_TEXT};">
        <b>How to use voice input:</b><br/>
        1. Click the text box below<br/>
        2. Use your device's built-in dictation:<br/>
        &nbsp;&nbsp;• <b>Windows:</b> Press <code>Win + H</code><br/>
        &nbsp;&nbsp;• <b>Mobile:</b> Tap the microphone 🎤 on your keyboard<br/>
        &nbsp;&nbsp;• <b>Mac:</b> Press <code>Fn Fn</code> or enable dictation<br/>
        3. Speak your question, then click "Send Voice Query"
        </div>
        """, unsafe_allow_html=True)
        voice_text = st.text_area("Speak or type here / यहाँ बोलें या लिखें:", key="voice_input", height=80)
        if st.button("🎤 Send Voice Query", key="send_voice") and voice_text:
            st.session_state.pending_query = voice_text
            st.rerun()

    # Chat export buttons
    if st.session_state.messages:
        with st.expander("📥 **Export & Share Chat**", expanded=False):
            export_cols = st.columns(5)
            chat_text = generate_chat_text(st.session_state.messages, st.session_state.user_profile)

            # Download as text
            export_cols[0].download_button(
                "📄 Download (.txt)",
                data=chat_text,
                file_name=f"setu_chat_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.txt",
                mime="text/plain",
                use_container_width=True,
            )

            # Download as PDF
            pdf_bytes = generate_chat_pdf(st.session_state.messages, st.session_state.user_profile)
            export_cols[1].download_button(
                "📥 Download (.pdf)",
                data=pdf_bytes,
                file_name=f"setu_chat_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

            # Copy action plan
            plan_text = ""
            for msg in st.session_state.messages:
                if msg["role"] == "assistant" and "Action Plan" in msg.get("content", ""):
                    plan_text = msg["content"]
                    break
            if not plan_text and st.session_state.messages:
                plan_text = st.session_state.messages[-1].get("content", "") if st.session_state.messages[-1]["role"] == "assistant" else ""

            export_cols[2].download_button(
                "📋 Action Plan",
                data=plan_text if plan_text else "No action plan generated yet. Ask SETU a question first!",
                file_name=f"setu_action_plan_{datetime.datetime.now().strftime('%Y%m%d')}.txt",
                mime="text/plain",
                use_container_width=True,
            )

            # WhatsApp share
            wa_text = chat_text[:1000].replace("\n", "%0A").replace(" ", "%20")
            wa_link = f"https://wa.me/?text={wa_text}"
            export_cols[3].markdown(f'<a href="{wa_link}" target="_blank" style="display:block;text-align:center;padding:0.6rem;background:linear-gradient(135deg,#25D366,#128C7E);color:white;border-radius:14px;text-decoration:none;font-weight:600;font-size:0.85rem;">📤 WhatsApp</a>', unsafe_allow_html=True)

            # Email Plan
            import urllib.parse
            mail_subject = urllib.parse.quote("My SETU AI Government Scheme Action Plan")
            mail_body = urllib.parse.quote(chat_text[:1500])
            mail_link = f"mailto:?subject={mail_subject}&body={mail_body}"
            export_cols[4].markdown(f'<a href="{mail_link}" style="display:block;text-align:center;padding:0.6rem;background:linear-gradient(135deg,#3B82F6,#1D4ED8);color:white;border-radius:14px;text-decoration:none;font-weight:600;font-size:0.85rem;">✉️ Email Plan</a>', unsafe_allow_html=True)

    # Example queries
    if not st.session_state.messages:
        st.markdown('<div class="section-header">💡 Try Asking</div>', unsafe_allow_html=True)
        ec1, ec2 = st.columns(2)
        examples = [
            ("🎓", "I am an SC student from Rajasthan, income 2 lakh. What scholarships can I get?"),
            ("👵", "मैं एक विधवा हूँ, BPL परिवार से। कौन सी पेंशन योजना है?"),
            ("🌾", "I'm a farmer with 2 acres. What government schemes are available?"),
            ("👧", "मेरी बेटी 5 साल की है। उसके लिए कौन सी बचत योजना है?"),
            ("🏥", "My family income is 1 lakh. Can I get Ayushman Bharat health card?"),
            ("💰", "I want to start a small business. What loans are available for OBC women?"),
        ]
        for i, (ic, q) in enumerate(examples):
            col = ec1 if i % 2 == 0 else ec2
            if col.button(f"{ic}  {q}", key=f"ex_{i}", use_container_width=True):
                st.session_state.pending_query = q; st.rerun()

    # Chat history
    for idx, msg in enumerate(st.session_state.messages):
        with st.chat_message(msg["role"], avatar="🙋" if msg["role"] == "user" else "🌉"):
            if msg["role"] == "assistant":
                rendered, _ = format_response_with_cards(msg["content"], SCHEME_DB, dm)
                st.markdown(rendered, unsafe_allow_html=True)
            else:
                st.markdown(msg["content"])
            # Feedback buttons for assistant messages
            if msg["role"] == "assistant":
                fb_cols = st.columns([1, 1, 10])
                fb_key = f"fb_{idx}"
                current_fb = st.session_state.feedback.get(str(idx), st.session_state.feedback.get(idx, None))
                if fb_cols[0].button("👍" if current_fb != "up" else "✅", key=f"up_{idx}", help="Helpful"):
                    st.session_state.feedback[str(idx)] = "up"
                    save_stats(st.session_state.users_helped, st.session_state.total_benefits, st.session_state.feedback)
                    st.rerun()
                if fb_cols[1].button("👎" if current_fb != "down" else "❌", key=f"dn_{idx}", help="Not helpful"):
                    st.session_state.feedback[str(idx)] = "down"
                    save_stats(st.session_state.users_helped, st.session_state.total_benefits, st.session_state.feedback)
                    st.rerun()

                # Smart follow-up chips on the latest assistant message
                if idx == len(st.session_state.messages) - 1:
                    _, matched_latest = format_response_with_cards(msg["content"], SCHEME_DB, dm)
                    top_scheme = matched_latest[0]["name"] if matched_latest else None
                    followups = (
                        [
                            f"📄 What documents are needed for {top_scheme}?",
                            f"📝 How do I apply step-by-step for {top_scheme}?",
                            "🌐 Explain this in simple Hindi",
                        ]
                        if top_scheme
                        else [
                            "📄 What documents should I keep ready?",
                            "🔍 Are there any state schemes for me?",
                            "🌐 Explain in simple Hindi",
                        ]
                    )
                    st.markdown(f'<div style="font-size:0.78rem;color:{TEXT_MUTED};margin:0.4rem 0 0.2rem;">💬 Suggested follow-ups:</div>', unsafe_allow_html=True)
                    fu_cols = st.columns(3)
                    for fu_i, fu_q in enumerate(followups):
                        if fu_cols[fu_i].button(fu_q, key=f"fu_{idx}_{fu_i}", use_container_width=True):
                            st.session_state.pending_query = fu_q
                            st.rerun()

    # Chat input
    user_input = None
    if "pending_query" in st.session_state:
        user_input = st.session_state.pending_query
        del st.session_state.pending_query
    else:
        user_input = st.chat_input("Ask about schemes... / योजनाओं के बारे में पूछें...")

    if user_input:
        # Resolve conversational references (multi-turn)
        user_input_resolved = resolve_references(
            user_input, st.session_state.messages,
            st.session_state.user_profile, st.session_state.schemes_discussed
        )

        # Build multi-turn context
        profile = st.session_state.user_profile
        context_parts = []

        # Add conversation memory (last 3 exchanges for context)
        recent_history = st.session_state.messages[-6:]  # last 3 Q&A pairs
        if recent_history:
            history_text = "\n".join(
                f"{'User' if m['role']=='user' else 'Assistant'}: {m['content'][:200]}"
                for m in recent_history
            )
            context_parts.append(f"[Previous conversation:\n{history_text}]")

        # Add profile context
        if profile:
            ctx = ", ".join(f"{k}: {v}" for k, v in profile.items())
            context_parts.append(f"[User profile: {ctx}]")

        # Add schemes already discussed
        if st.session_state.schemes_discussed:
            context_parts.append(f"[Schemes already discussed: {', '.join(st.session_state.schemes_discussed[-5:])}]")

        enhanced = user_input_resolved + "\n\n" + "\n".join(context_parts) if context_parts else user_input_resolved

        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user", avatar="🙋"):
            st.markdown(user_input)

        with st.chat_message("assistant", avatar="🌉"):
            # Skeleton loading first
            progress_placeholder = st.empty()
            agents = ["Language", "Eligibility", "Verification", "Opportunity", "Planner"]

            # Fun facts while loading
            fun_facts = [
                "💡 Did you know? PM Kisan has benefited over 11 crore farmers!",
                "💡 Ayushman Bharat covers 1,929+ medical procedures — completely free!",
                "💡 MGNREGA guarantees 100 days of work — it's your legal right!",
                "💡 India has 400+ government schemes across states and center!",
                "💡 You can get a MUDRA loan without any collateral — up to ₹10 lakh!",
            ]

            def show_progress(active_idx):
                steps_html = '<div class="progress-pipeline">'
                for i, a in enumerate(agents):
                    if i < active_idx: cls = "prog-done"
                    elif i == active_idx: cls = "prog-active"
                    else: cls = "prog-wait"
                    steps_html += f'<div class="prog-step {cls}">{a}</div>'
                    if i < len(agents) - 1: steps_html += '<span class="prog-arrow">→</span>'
                steps_html += '</div>'
                # Add fun fact
                fact_idx = active_idx % len(fun_facts)
                steps_html += f'<div style="text-align:center;font-size:0.8rem;color:{TEXT_MUTED};margin-top:0.5rem;animation:fadeInUp 0.5s ease;">{fun_facts[fact_idx]}</div>'
                progress_placeholder.markdown(steps_html, unsafe_allow_html=True)

            show_progress(0)

            try:
                import threading, queue
                result_q = queue.Queue()

                history_snapshot = list(st.session_state.messages[:-1])
                profile_snapshot = dict(st.session_state.user_profile)

                def run_pipeline():
                    try:
                        r = run_setu(
                            enhanced,
                            conversation_history=history_snapshot,
                            user_profile=profile_snapshot,
                        )
                        result_q.put(("ok", r))
                    except Exception as e:
                        result_q.put(("err", str(e)))

                t = threading.Thread(target=run_pipeline, daemon=True)
                t.start()

                step = 0
                while t.is_alive():
                    time.sleep(8)
                    if step < len(agents) - 1:
                        step += 1
                        show_progress(step)

                show_progress(len(agents))  # all done

                status, payload = result_q.get_nowait()
                progress_placeholder.empty()

                if status == "ok":
                    result = payload
                    response = result.get("final_response", "Error processing query.")
                    st.session_state.agent_trace = result.get("agent_trace", [])
                    st.session_state.verification_data = result.get("verification", None)

                    # Track discussed schemes
                    for scheme in result.get("eligible_schemes", []):
                        if scheme not in st.session_state.schemes_discussed:
                            st.session_state.schemes_discussed.append(scheme)

                    # Update & persist impact counters
                    st.session_state.users_helped += 1
                    benefit_amount = len(result.get("eligible_schemes", [])) * 15000  # estimate
                    st.session_state.total_benefits += benefit_amount
                    save_stats(st.session_state.users_helped, st.session_state.total_benefits, st.session_state.feedback)

                    # Smooth streaming reveal before settling into rich cards on rerun
                    stream_box = st.empty()
                    words = response.split(" ")
                    acc = []
                    step_sz = max(4, len(words) // 18)
                    for wi in range(0, len(words), step_sz):
                        acc.extend(words[wi:wi + step_sz])
                        stream_box.markdown(" ".join(acc) + " ▌")
                        time.sleep(0.02)
                    stream_box.empty()

                    # Format response with rich scheme cards
                    formatted_response, matched = format_response_with_cards(response, SCHEME_DB, dm)
                    st.markdown(formatted_response, unsafe_allow_html=True)

                    # Generate and offer document checklist PDF if schemes found
                    if matched:
                        checklist_pdf = generate_checklist_pdf(matched)
                        st.download_button(
                            "📄 Download Document Checklist (PDF)",
                            data=checklist_pdf,
                            file_name=f"setu_checklist_{datetime.datetime.now().strftime('%Y%m%d')}.pdf",
                            mime="application/pdf",
                            key=f"checklist_{len(st.session_state.messages)}",
                        )

                    conf = result.get("overall_confidence", 0)
                    if conf > 0:
                        if conf >= 0.7: st.success(f"✅ Confidence: {conf:.0%} — Verified against official sources")
                        elif conf >= 0.4: st.warning(f"⚠️ Confidence: {conf:.0%} — Some claims need manual check")
                        else: st.error(f"❌ Confidence: {conf:.0%} — Please verify independently")
                else:
                    response = f"⚠️ Error: {payload}\n\nPlease ensure GROQ_API_KEY is set in your .env file or Streamlit secrets."
                    st.error(response)

            except Exception as e:
                progress_placeholder.empty()
                response = f"⚠️ Error: {str(e)}"
                st.error(response)

        st.session_state.messages.append({"role": "assistant", "content": response})
        st.rerun()


# ===== PAGE: EXPLORE SCHEMES =====
elif page == "🔍 Explore Schemes":
    st.markdown("## 🔍 Explore All Schemes")
    st.markdown(f"Browse **{len(SCHEME_DB)}** verified government schemes across **{len(set(s['level'] for s in SCHEME_DB))}** states and central government.")

    # Filters
    all_cats = sorted(set(s["cat"] for s in SCHEME_DB))
    all_levels = sorted(set(s["level"] for s in SCHEME_DB))
    all_groups = sorted(set(s["group"] for s in SCHEME_DB))

    with st.container(border=True):
        fc1, fc2, fc3 = st.columns(3)
        f_cat = fc1.selectbox("Filter by Type", ["All"] + all_cats)
        f_level = fc2.selectbox("Filter by Level", ["All"] + all_levels)
        f_search = fc3.text_input("🔍 Search schemes", placeholder="Type scheme name...")

    filtered = SCHEME_DB
    if f_cat != "All": filtered = [s for s in filtered if s["cat"] == f_cat]
    if f_level != "All": filtered = [s for s in filtered if s["level"] == f_level]
    if f_search: filtered = [s for s in filtered if f_search.lower() in s["name"].lower() or f_search.lower() in s.get("benefits", "").lower()]

    st.markdown(f"**Showing {len(filtered)} of {len(SCHEME_DB)} schemes**")

    # Scheme cards
    for s in filtered:
        color = CAT_COLORS.get(s["cat"], "#666")
        income_text = f"Income limit: ₹{s['income_limit']:,}/year" if s["income_limit"] else "No income limit"
        docs = s.get("documents", "Check official portal")
        deadline = s.get("deadline", "Check official portal")
        helpline = s.get("helpline", "")
        helpline_html = f'<div style="margin-top:0.3rem;font-size:0.78rem;">📞 Helpline: <b>{helpline}</b></div>' if helpline else ""

        st.markdown(textwrap.dedent(f"""\
<div class="scheme-card">
<div class="scheme-name">{s['icon']} {s['name']}</div>
<div class="scheme-meta">{s['level']} Government • {income_text} • 📅 {deadline}</div>
<span class="scheme-tag" style="background:{color}20; color:{color}; border:1px solid {color}40;">{s['cat']}</span>
<span class="scheme-tag" style="background:#FF993320; color:#C2410C; border:1px solid #FF993340;">{s['group']}</span>
<div style="margin-top:0.5rem; font-size:0.88rem; color:{TEXT_SECONDARY};">💰 <b>Benefits:</b> {s['benefits']}</div>
<details style="margin-top:0.5rem;">
<summary style="font-size:0.82rem;cursor:pointer;color:#FF9933;font-weight:600;">📄 Documents & How to Apply</summary>
<div style="font-size:0.82rem;margin-top:0.3rem;padding:0.5rem;background:{'#2a2a3e' if dm else '#FFF7ED'};border-radius:8px;">
<b>Documents needed:</b> {docs}<br/>
<b>Deadline:</b> {deadline}
</div>
</details>
{helpline_html}
<div style="margin-top:0.3rem; font-size:0.78rem;"><a href="{s['url']}" target="_blank" style="color:#3B82F6;">🔗 Official Portal</a></div>
</div>"""), unsafe_allow_html=True)


# ===== PAGE: COMPARE SCHEMES =====
elif page == "⚖️ Compare Schemes":
    st.markdown("## ⚖️ Compare Schemes Side-by-Side")
    st.markdown("Select 2-3 schemes to compare their eligibility, benefits, and documents.")

    scheme_names = [s["name"] for s in SCHEME_DB]
    with st.container(border=True):
        cc1, cc2, cc3 = st.columns(3)
        s1 = cc1.selectbox("Scheme 1", ["(none)"] + scheme_names, key="cmp1")
        s2 = cc2.selectbox("Scheme 2", ["(none)"] + scheme_names, key="cmp2")
        s3 = cc3.selectbox("Scheme 3 (optional)", ["(none)"] + scheme_names, key="cmp3")

    selected = [s for s in [s1, s2, s3] if s != "(none)"]

    if len(selected) >= 2:
        schemes = [next(s for s in SCHEME_DB if s["name"] == name) for name in selected]

        # Comparison table
        st.markdown("### 📊 Comparison")

        # Build comparison data
        fields = [
            ("🏷️ Category", "cat"),
            ("🏛️ Level", "level"),
            ("👥 Target Group", "group"),
            ("💰 Benefits", "benefits"),
            ("💵 Income Limit", None),
            ("📄 Documents", "documents"),
            ("📅 Deadline", "deadline"),
            ("📞 Helpline", "helpline"),
        ]

        header = "| Feature |" + "|".join(f" **{s['icon']} {s['name'][:30]}** " for s in schemes) + "|"
        separator = "|---|" + "|".join("---" for _ in schemes) + "|"
        rows = [header, separator]

        for label, key in fields:
            row = f"| {label} |"
            for s in schemes:
                if key is None:  # Income limit special handling
                    val = f"₹{s['income_limit']:,}/yr" if s.get("income_limit") else "No limit"
                elif key == "helpline":
                    val = s.get(key, "N/A")
                elif key == "documents":
                    val = s.get(key, "Check portal")[:60] + "..."
                else:
                    val = s.get(key, "N/A")
                row += f" {val} |"
            rows.append(row)

        # Portal links row
        row = "| 🔗 Portal |"
        for s in schemes:
            row += f" [{s['url'].split('//')[1][:25]}]({s['url']}) |"
        rows.append(row)

        st.markdown("\n".join(rows))

        # Visual comparison cards
        st.markdown("### 🎴 Visual Cards")
        card_cols = st.columns(len(schemes))
        for col, s in zip(card_cols, schemes):
            color = CAT_COLORS.get(s["cat"], "#666")
            income_text = f"₹{s['income_limit']:,}/yr" if s.get("income_limit") else "No limit"
            col.markdown(textwrap.dedent(f"""\
<div class="scheme-card" style="border-top:4px solid {color};">
<div style="font-size:2rem;text-align:center;">{s['icon']}</div>
<div class="scheme-name" style="text-align:center;">{s['name']}</div>
<hr style="border-color:{color}40;"/>
<div style="font-size:0.85rem;"><b>💰 Benefits:</b><br/>{s['benefits']}</div>
<div style="font-size:0.85rem;margin-top:0.5rem;"><b>💵 Income Limit:</b> {income_text}</div>
<div style="font-size:0.85rem;margin-top:0.5rem;"><b>👥 For:</b> {s['group']}</div>
<div style="font-size:0.85rem;margin-top:0.5rem;"><b>📅 Deadline:</b> {s.get('deadline', 'N/A')}</div>
<div style="font-size:0.82rem;margin-top:0.5rem;"><b>📄 Documents:</b><br/>{s.get('documents', 'Check portal')}</div>
<div style="text-align:center;margin-top:0.8rem;"><a href="{s['url']}" target="_blank" style="color:#3B82F6;font-weight:600;">🔗 Apply Now</a></div>
</div>"""), unsafe_allow_html=True)
    else:
        st.info("👆 Select at least 2 schemes above to compare them side-by-side.")

        # Quick suggestions (clickable!)
        st.markdown("### 💡 Popular Comparisons (Click to Compare)")
        sugg_cols = st.columns(3)
        suggestions = [
            ("🏥 Health Schemes", "Ayushman Bharat (PM-JAY)", "Rajasthan Chiranjeevi Yojana"),
            ("🎓 Scholarship Options", "Central Sector Scholarship (CSSS)", "Post-Matric Scholarship for SC Students"),
            ("💰 Loan Schemes", "PM Mudra Yojana", "Stand-Up India"),
        ]
        for idx, (col, (title, left_s, right_s)) in enumerate(zip(sugg_cols, suggestions)):
            if col.button(f"{title}\n\n{left_s.split('(')[0].strip()} vs {right_s.split('(')[0].strip()}", use_container_width=True, key=f"pop_cmp_{idx}"):
                st.session_state.cmp1 = left_s
                st.session_state.cmp2 = right_s
                st.session_state.cmp3 = "(none)"
                st.rerun()


# ===== PAGE: ELIGIBILITY CHECK =====
elif page == "✅ Eligibility Check":
    st.markdown("## ✅ Quick Eligibility Check")
    st.markdown("Select a scheme and fill your details to get an instant eligibility assessment.")

    scheme_names = [s["name"] for s in SCHEME_DB]
    selected = st.selectbox("Select Scheme", scheme_names)
    scheme = next(s for s in SCHEME_DB if s["name"] == selected)

    st.markdown(f"""<div class="scheme-card">
        <div class="scheme-name">{scheme['icon']} {scheme['name']}</div>
        <div class="scheme-meta">{scheme['level']} • {scheme['cat']} • Target: {scheme['group']}</div>
        <div style="font-size:0.9rem; margin-top:0.3rem;">💰 {scheme['benefits']}</div>
        <div style="font-size:0.82rem; margin-top:0.3rem;">📄 <b>Documents:</b> {scheme.get('documents', 'Check portal')}</div>
        <div style="font-size:0.82rem; margin-top:0.3rem;">📅 <b>Deadline:</b> {scheme.get('deadline', 'Check portal')}</div>
    </div>""", unsafe_allow_html=True)

    st.markdown("### Fill Your Details")
    ec1, ec2 = st.columns(2)
    e_cat = ec1.selectbox("Your Category", ["SC", "ST", "OBC", "MBC", "EWS", "Minority", "General"], key="elig_cat")
    e_state = ec2.selectbox("Your State", ["Rajasthan", "Uttar Pradesh", "Bihar", "Madhya Pradesh", "Maharashtra", "Other"], key="elig_state")
    ec3, ec4 = st.columns(2)
    e_income = ec3.number_input("Annual Family Income (₹)", min_value=0, value=200000, step=10000, key="elig_income")
    e_gender = ec4.selectbox("Gender", ["Male", "Female", "Other"], key="elig_gender")

    if st.button("🔍 Check Eligibility", use_container_width=True, key="check_elig"):
        eligible = True
        reasons_yes = []
        reasons_no = []

        # Category check
        grp = scheme["group"]
        # Broad group matching
        open_groups = ["All", "Farmer", "Farmers", "Rural", "Girl Child", "Orphan", "Widow",
                       "BPL/SECC", "BPL/EWS/LIG", "BPL Women", "BPL Families", "BPL/AAY/PHH",
                       "Unorganized Workers (18-40)", "Micro Entrepreneurs", "Artisans/Craftspeople",
                       "Pregnant Women", "All (Rajasthan)", "Students (Bihar)", "Girl Child (UP)", "Women (21-60)"]
        if grp in open_groups:
            reasons_yes.append(f"✅ Open to your group ({grp})")
        elif e_cat in grp:
            reasons_yes.append(f"✅ Your category ({e_cat}) is eligible")
        elif grp == "SC/ST/OBC" and e_cat in ["SC", "ST", "OBC"]:
            reasons_yes.append(f"✅ Your category ({e_cat}) is eligible")
        elif grp == "SC/ST/OBC/MBC/EWS" and e_cat in ["SC", "ST", "OBC", "MBC", "EWS"]:
            reasons_yes.append(f"✅ Your category ({e_cat}) is eligible")
        elif grp == "SC/ST/Women" and (e_cat in ["SC", "ST"] or e_gender == "Female"):
            reasons_yes.append(f"✅ Category/gender eligible for {grp}")
        elif "SC/ST/OBC/Minority" in grp and e_cat in ["SC", "ST", "OBC", "Minority"]:
            if "Girls" in grp:
                if e_gender == "Female":
                    reasons_yes.append(f"✅ Category ({e_cat}) + Female eligible")
                else:
                    reasons_no.append(f"❌ This scheme is for female students only")
                    eligible = False
            else:
                reasons_yes.append(f"✅ Your category ({e_cat}) is eligible")
        elif grp == "MBC Girls":
            if e_cat == "MBC" and e_gender == "Female":
                reasons_yes.append("✅ MBC Female — eligible")
            else:
                reasons_no.append(f"❌ This scheme is for MBC female students")
                eligible = False
        else:
            reasons_no.append(f"❌ Category mismatch: scheme is for {grp}, you selected {e_cat}")
            eligible = False

        # Income check
        if scheme["income_limit"]:
            if e_income <= scheme["income_limit"]:
                reasons_yes.append(f"✅ Income ₹{e_income:,} is within limit of ₹{scheme['income_limit']:,}")
            else:
                reasons_no.append(f"❌ Income ₹{e_income:,} exceeds limit of ₹{scheme['income_limit']:,}")
                eligible = False
        else:
            reasons_yes.append("✅ No income restriction")

        # State check
        state_schemes = {"Rajasthan": "Rajasthan", "Uttar Pradesh": "Uttar Pradesh",
                         "Madhya Pradesh": "Madhya Pradesh", "Bihar": "Bihar"}
        scheme_state = None
        for st_name in state_schemes:
            if st_name in scheme["level"]:
                scheme_state = st_name
                break

        if scheme_state and e_state != scheme_state:
            reasons_no.append(f"❌ This is a {scheme_state} state scheme but you selected {e_state}")
            eligible = False
        elif scheme_state:
            reasons_yes.append(f"✅ You are from {scheme_state} — eligible for state scheme")
        else:
            reasons_yes.append("✅ Central scheme — available in all states")

        # Display result
        st.markdown("---")
        if eligible:
            st.balloons()
            st.success(f"### ✅ You appear ELIGIBLE for {scheme['name']}")
        else:
            st.error(f"### ❌ You may NOT be eligible for {scheme['name']}")

        for r in reasons_yes:
            st.markdown(f"<span style='color:#10B981; font-size:0.9rem;'>{r}</span>", unsafe_allow_html=True)
        for r in reasons_no:
            st.markdown(f"<span style='color:#EF4444; font-size:0.9rem;'>{r}</span>", unsafe_allow_html=True)

        st.markdown(f"\n🔗 [Visit Official Portal]({scheme['url']})")

        # Document checklist
        if eligible and scheme.get("documents"):
            st.markdown("### 📄 Document Checklist")
            for doc in scheme["documents"].split(", "):
                st.checkbox(doc, key=f"doc_{doc[:20]}")

        # Helpline
        if scheme.get("helpline"):
            st.info(f"📞 **Helpline:** {scheme['helpline']} — Call for more details")

        st.warning("⚠️ This is a preliminary check. Please verify eligibility criteria on the official portal before applying.")


# ===== PAGE: DOCUMENT CHECKLIST =====
elif page == "📄 Document Checklist":
    st.markdown("## 📄 Document Checklist Generator")
    st.markdown("Select schemes you're applying for and get a **printable PDF checklist** with all required documents, portal links, and helpline numbers.")

    # Scheme selection
    scheme_names = [s["name"] for s in SCHEME_DB]
    selected_schemes = st.multiselect(
        "Select schemes to generate checklist for:",
        scheme_names,
        default=st.session_state.schemes_discussed[:3] if st.session_state.schemes_discussed else [],
        max_selections=8,
    )

    if selected_schemes:
        matched = [s for s in SCHEME_DB if s["name"] in selected_schemes]

        # Preview
        st.markdown(f"### 📋 Checklist Preview — {len(matched)} Schemes")

        # Collect all unique documents
        all_docs = set()
        for s in matched:
            for doc in s.get("documents", "").split(", "):
                if doc.strip():
                    all_docs.add(doc.strip())

        # Summary cards
        for s in matched:
            color = CAT_COLORS.get(s["cat"], "#666")
            docs = s.get("documents", "Check official portal")
            helpline_line = f'<div style="font-size:0.78rem;margin-top:0.2rem;">📞 Helpline: <b>{s.get("helpline")}</b></div>' if s.get("helpline") else ""
            st.markdown(textwrap.dedent(f"""\
<div class="scheme-card" style="border-left:4px solid {color};">
<div class="scheme-name">{s['icon']} {s['name']}</div>
<div style="font-size:0.85rem;margin:0.3rem 0;">💰 {s['benefits']}</div>
<div style="font-size:0.82rem;color:{TEXT_MUTED};">📅 Deadline: {s.get('deadline', 'Check portal')}</div>
<div style="font-size:0.82rem;margin-top:0.3rem;"><b>📄 Documents:</b> {docs}</div>
<div style="font-size:0.78rem;margin-top:0.3rem;"><a href="{s['url']}" target="_blank" style="color:#3B82F6;">🔗 {s['url']}</a></div>
{helpline_line}
</div>"""), unsafe_allow_html=True)

        # Document summary
        st.markdown("### 📝 All Documents You Need")
        st.markdown(f"**{len(all_docs)} unique documents** required across {len(matched)} schemes:")
        for doc in sorted(all_docs):
            st.checkbox(doc, key=f"cl_{doc[:25]}")

        # PDF download
        st.markdown("---")
        checklist_pdf = generate_checklist_pdf(matched)
        dc1, dc2 = st.columns(2)
        dc1.download_button(
            "📥 Download Checklist (PDF)",
            data=checklist_pdf,
            file_name=f"setu_document_checklist_{datetime.datetime.now().strftime('%Y%m%d')}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
        # Text version
        text_lines = ["SETU — Document Checklist\n"]
        for s in matched:
            text_lines.append(f"\n{'='*50}")
            text_lines.append(f"{s['name']}")
            text_lines.append(f"  Benefits: {s.get('benefits', 'N/A')}")
            text_lines.append(f"  Deadline: {s.get('deadline', 'Check portal')}")
            text_lines.append(f"  Documents: {s.get('documents', 'Check portal')}")
            text_lines.append(f"  Portal: {s.get('url', 'N/A')}")
            if s.get("helpline"):
                text_lines.append(f"  Helpline: {s['helpline']}")
        dc2.download_button(
            "📄 Download Checklist (TXT)",
            data="\n".join(text_lines),
            file_name=f"setu_document_checklist_{datetime.datetime.now().strftime('%Y%m%d')}.txt",
            mime="text/plain",
            use_container_width=True,
        )

        st.info("💡 **Tip:** Print this checklist and take it to your nearest CSC center or government office for assistance.")
    else:
        st.info("👆 Select one or more schemes above to generate your document checklist.")

        # Quick shortcuts based on discussed schemes
        if st.session_state.schemes_discussed:
            st.markdown("### 💡 Based on Your Chat")
            st.markdown(f"You discussed these schemes: **{', '.join(st.session_state.schemes_discussed[:5])}**")
            st.markdown("Select them above to generate a checklist!")


# ===== PAGE: DEADLINES =====
elif page == "📅 Deadlines":
    st.markdown("## 📅 Scheme Deadlines & Calendar")
    st.markdown("See application deadlines for all schemes at a glance. Never miss a deadline!")

    # Current month highlight
    now = datetime.datetime.now()
    current_month = now.strftime("%B %Y")
    st.markdown(f"""<div style="background:linear-gradient(135deg, #FF9933, #F5A623); padding:1rem 1.5rem; border-radius:16px; text-align:center; margin-bottom:1.5rem;">
        <div style="font-size:1.5rem; color:white;">📅</div>
        <div style="font-size:1.1rem; font-weight:700; color:white;">{current_month}</div>
        <div style="font-size:0.85rem; color:rgba(255,255,255,0.9);">Check which schemes are open for applications right now</div>
    </div>""", unsafe_allow_html=True)

    # Categorize deadlines
    open_ongoing = [s for s in SCHEME_DB if "Open" in s.get("deadline", "") or "ongoing" in s.get("deadline", "").lower()]
    seasonal = [s for s in SCHEME_DB if s not in open_ongoing]

    # Open / Ongoing schemes
    st.markdown(f'<div class="section-header">🟢 Always Open ({len(open_ongoing)} schemes)</div>', unsafe_allow_html=True)
    st.markdown("These schemes accept applications year-round:")

    oc1, oc2 = st.columns(2)
    for idx, s in enumerate(open_ongoing):
        col = oc1 if idx % 2 == 0 else oc2
        color = CAT_COLORS.get(s["cat"], "#666")
        col.markdown(f"""<div style="background:{CARD_BG};border-left:3px solid #10B981;border-radius:0 10px 10px 0;padding:0.6rem 0.8rem;margin:0.3rem 0;font-size:0.85rem;color:{CARD_TEXT};">
            {s['icon']} <b>{s['name'][:40]}</b><br/>
            <span style="font-size:0.75rem;color:{TEXT_MUTED};">{s['cat']} • {s.get('deadline', 'Open')}</span>
        </div>""", unsafe_allow_html=True)

    # Seasonal / dated schemes
    if seasonal:
        st.markdown(f'<div class="section-header">📆 Seasonal Deadlines ({len(seasonal)} schemes)</div>', unsafe_allow_html=True)
        st.markdown("These schemes have specific application windows:")

        # Sort by deadline text for grouping
        months_order = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

        for s in seasonal:
            color = CAT_COLORS.get(s["cat"], "#666")
            deadline = s.get("deadline", "Check portal")

            # Determine urgency
            is_urgent = any(m in deadline for m in [now.strftime("%b"), months_order[(now.month) % 12]])
            border_color = "#EF4444" if is_urgent else color

            urgent_badge = '<span style="background:#EF4444;color:white;padding:2px 8px;border-radius:10px;font-size:0.7rem;font-weight:700;margin-left:0.5rem;">⚡ APPLY NOW</span>' if is_urgent else ""

            st.markdown(textwrap.dedent(f"""\
<div class="scheme-card" style="border-left:4px solid {border_color};">
<div class="scheme-name">{s['icon']} {s['name']} {urgent_badge}</div>
<div style="font-size:0.88rem;color:{TEXT_SECONDARY};margin:0.3rem 0;">📅 <b>Deadline:</b> {deadline} &nbsp;&nbsp;•&nbsp;&nbsp; 💰 {s['benefits']}</div>
<div style="font-size:0.82rem;color:{TEXT_MUTED};">{s['level']} • {s['group']}</div>
<div style="font-size:0.78rem;margin-top:0.3rem;"><a href="{s['url']}" target="_blank" style="color:#3B82F6;">🔗 Apply on official portal</a></div>
</div>"""), unsafe_allow_html=True)

    # Monthly overview
    st.markdown('<div class="section-header">📊 Monthly Application Windows</div>', unsafe_allow_html=True)
    month_data = {}
    for s in SCHEME_DB:
        dl = s.get("deadline", "")
        for m in months_order:
            if m in dl:
                if m not in month_data:
                    month_data[m] = []
                month_data[m].append(s["name"])

    if month_data:
        for month in months_order:
            if month in month_data:
                current = " 👈 **NOW**" if month == now.strftime("%b") else ""
                schemes_list = ", ".join(month_data[month][:3])
                more = f" +{len(month_data[month])-3} more" if len(month_data[month]) > 3 else ""
                st.markdown(f"**{month}**{current}: {schemes_list}{more}")
    else:
        st.info("Most schemes in the database have open/ongoing application periods.")


# ===== PAGE: HELPLINES & CSC =====
elif page == "📞 Helplines & CSC":
    st.markdown("## 📞 Helpline Numbers & CSC Locator")
    st.markdown("**Toll-free helpline numbers** for all major government schemes and the **CSC center locator** to find your nearest Common Service Center.")

    # CSC Locator prominent link
    st.markdown(f"""<div style="background:linear-gradient(135deg, #FF9933, #F5A623); padding:1.5rem; border-radius:16px; text-align:center; margin-bottom:1.5rem;">
        <div style="font-size:2rem; color:white;">📍</div>
        <div style="font-size:1.2rem; font-weight:700; color:white; margin:0.3rem 0;">Find Your Nearest CSC Center</div>
        <div style="font-size:0.85rem; color:rgba(255,255,255,0.9); margin-bottom:0.8rem;">Common Service Centers help you apply for schemes, get certificates, and more</div>
        <a href="https://locator.csccloud.in/" target="_blank" style="display:inline-block; padding:0.6rem 2rem; background:white; color:#C2410C; border-radius:25px; text-decoration:none; font-weight:700; font-size:0.9rem;">🔍 Open CSC Locator</a>
    </div>""", unsafe_allow_html=True)

    # Helpline cards
    st.markdown('<div class="section-header">📞 Scheme Helplines (Toll-Free)</div>', unsafe_allow_html=True)

    for hl in HELPLINES:
        url_html = f' • <a href="{hl["url"]}" target="_blank" style="color:#3B82F6;">Visit Portal</a>' if hl.get("url") else ""
        st.markdown(textwrap.dedent(f"""\
<div class="helpline-card">
<div style="font-size:2rem;">{hl['icon']}</div>
<div>
<div class="helpline-name">{hl['name']}</div>
<div class="helpline-number">📞 {hl['number']}</div>
<div class="helpline-desc">{hl['desc']}{url_html}</div>
</div>
</div>"""), unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 📱 Useful Apps")
    app_cols = st.columns(3)
    apps = [
        ("Mera Ration", "Track your ration entitlements & nearest FPS", "🍚"),
        ("UMANG", "400+ govt services in one app", "📱"),
        ("DigiLocker", "Store your certificates digitally", "📂"),
    ]
    for col, (name, desc, icon) in zip(app_cols, apps):
        col.markdown(f"""<div class="scheme-card" style="text-align:center;">
            <div style="font-size:2rem;">{icon}</div>
            <div style="font-weight:700;margin:0.3rem 0;">{name}</div>
            <div style="font-size:0.82rem;color:{TEXT_MUTED};">{desc}</div>
        </div>""", unsafe_allow_html=True)


# ===== PAGE: HOW IT WORKS =====
elif page == "ℹ️ How It Works":
    st.markdown("## ℹ️ How SETU Works")
    st.markdown(f"SETU uses **5 specialized AI agents** powered by **{ACTIVE_MODEL} via Groq** to process your query across **{len(SCHEME_DB)} verified schemes**.")

    st.markdown("""<div style="display:flex; align-items:center; justify-content:center; gap:0.3rem; margin:1rem 0 2rem; flex-wrap:wrap;">
        <div style="display:flex; flex-direction:column; align-items:center; padding:0.8rem 0.6rem; border-radius:12px; min-width:110px; text-align:center; background:#EEF2FF;">
            <span style="font-size:1.8rem;">🌐</span><span style="font-size:0.8rem; font-weight:700; color:#4338CA; -webkit-text-fill-color:#4338CA;">Language<br/>Detection</span></div>
        <span style="font-size:1.4rem; color:#9CA3AF; -webkit-text-fill-color:#9CA3AF;">→</span>
        <div style="display:flex; flex-direction:column; align-items:center; padding:0.8rem 0.6rem; border-radius:12px; min-width:110px; text-align:center; background:#FFF7ED;">
            <span style="font-size:1.8rem;">🔍</span><span style="font-size:0.8rem; font-weight:700; color:#C2410C; -webkit-text-fill-color:#C2410C;">Scheme<br/>Matching</span></div>
        <span style="font-size:1.4rem; color:#9CA3AF; -webkit-text-fill-color:#9CA3AF;">→</span>
        <div style="display:flex; flex-direction:column; align-items:center; padding:0.8rem 0.6rem; border-radius:12px; min-width:110px; text-align:center; background:#F0FDF4;">
            <span style="font-size:1.8rem;">✅</span><span style="font-size:0.8rem; font-weight:700; color:#166534; -webkit-text-fill-color:#166534;">Fact<br/>Verification</span></div>
        <span style="font-size:1.4rem; color:#9CA3AF; -webkit-text-fill-color:#9CA3AF;">→</span>
        <div style="display:flex; flex-direction:column; align-items:center; padding:0.8rem 0.6rem; border-radius:12px; min-width:110px; text-align:center; background:#FDF2F8;">
            <span style="font-size:1.8rem;">💼</span><span style="font-size:0.8rem; font-weight:700; color:#BE185D; -webkit-text-fill-color:#BE185D;">Opportunity<br/>Search</span></div>
        <span style="font-size:1.4rem; color:#9CA3AF; -webkit-text-fill-color:#9CA3AF;">→</span>
        <div style="display:flex; flex-direction:column; align-items:center; padding:0.8rem 0.6rem; border-radius:12px; min-width:110px; text-align:center; background:#FFFBEB;">
            <span style="font-size:1.8rem;">📝</span><span style="font-size:0.8rem; font-weight:700; color:#92400E; -webkit-text-fill-color:#92400E;">Action<br/>Plan</span></div>
    </div>""", unsafe_allow_html=True)

    agents_info = [
        ("🌐 Language & Intake Agent", "Detects Hindi/English, extracts structured user profile (category, state, income, education) from natural language. Supports multi-turn conversation memory.", "#4338CA"),
        ("🔍 Eligibility & Scheme Agent", f"Uses RAG (Retrieval Augmented Generation) to search document chunks in ChromaDB across {len(SCHEME_DB)} schemes. Constructs a prompt with retrieved context for {ACTIVE_MODEL}. Never answers from memory alone.", "#C2410C"),
        ("✅ Verification & Grounding Agent", "Independently verifies each claim using a deterministic formula: **confidence = 0.3 × citation + 0.3 × similarity + 0.4 × coverage**. Not an LLM self-assessment.", "#166534"),
        ("💼 Opportunity Agent", "Searches PMKVY skill training and NCS job portal data for relevant livelihood opportunities beyond just welfare schemes.", "#BE185D"),
        ("📝 Planner & Action Agent", "Creates actionable step-by-step plans with document checklists, portal links, helpline numbers, and draft messages the user can send to their local office.", "#92400E"),
    ]

    for name, desc, color in agents_info:
        st.markdown(f"""<div class="agent-card" style="border-left: 4px solid {color};">
            <div class="agent-name" style="color: {color} !important;">{name}</div>
            <div class="agent-desc">{desc}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 🏗️ Technology Stack")
    tc1, tc2, tc3, tc4 = st.columns(4)
    for col, icon, name, desc in [
        (tc1, "🤖", ACTIVE_MODEL, "Groq Cloud LLM"),
        (tc2, "🔗", "LangGraph", "Agent orchestration"),
        (tc3, "📊", "ChromaDB", "Vector database"),
        (tc4, "🖥️", "Streamlit", "Chat interface"),
    ]:
        col.markdown(f"""<div class="tech-card">
            <div style="font-size:2rem;">{icon}</div>
            <div style="font-weight:600; font-size:0.9rem;">{name}</div>
            <div style="font-size:0.75rem; opacity:0.7;">{desc}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 🎯 SDG Alignment")
    for sdg, goal, how in [
        ("SDG 1", "No Poverty", "Connects BPL families to welfare pensions, housing, food security, MGNREGA"),
        ("SDG 4", "Quality Education", "Matches students with scholarships, education loans, skill training"),
        ("SDG 8", "Decent Work", "Links to PMKVY skill training, MUDRA loans, Stand-Up India, NCS jobs"),
        ("SDG 10", "Reduced Inequalities", "Targets SC, ST, OBC, minorities, widows, women, artisans"),
    ]:
        st.markdown(f"**{sdg} — {goal}**: {how}")

    st.markdown("---")
    st.markdown("### 🎬 Interactive Demo Walkthrough")
    demo_tabs = st.tabs(["1️⃣ User Query", "2️⃣ 5-Agent Trace", "3️⃣ Verified Output"])
    with demo_tabs[0]:
        st.info("**Sample Input:** *\"I am an SC student from Rajasthan, family income ₹2 lakh. What scholarships can I get?\"*")
        st.caption("Extracted Profile: Category=`SC`, State=`Rajasthan`, Income=`₹2,00,000`, Occupation=`Student`")
    with demo_tabs[1]:
        st.markdown(
            "- **🌐 Language:** Detected English, extracted structured profile\n"
            "- **🔍 Eligibility:** Retrieved 5 chunks from ChromaDB (`Post-Matric Scholarship SC`, `Ambedkar DBT Voucher`)\n"
            "- **✅ Verification:** Confidence **86% (VERIFIED)** — citations + similarity + claim coverage\n"
            "- **💼 Opportunity:** Matched PMKVY & NCS student internship portals\n"
            "- **📝 Planner:** Built document checklist + `scholarships.gov.in` apply steps"
        )
    with demo_tabs[2]:
        st.success("**Top Match:** Post-Matric Scholarship for SC Students (Full tuition + maintenance allowance) — Helpline `0120-6619540`")

    st.markdown("---")
    st.markdown("### 📊 Database Stats")
    stats_cols = st.columns(4)
    stats_cols[0].metric("Total Schemes", len(SCHEME_DB))
    stats_cols[1].metric("States Covered", len(set(s["level"] for s in SCHEME_DB)))
    stats_cols[2].metric("Categories", len(set(s["cat"] for s in SCHEME_DB)))
    stats_cols[3].metric("With Helplines", sum(1 for s in SCHEME_DB if s.get("helpline")))
