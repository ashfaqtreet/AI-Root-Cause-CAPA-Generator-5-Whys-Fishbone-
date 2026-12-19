import base64
import html
import inspect
import io
import json
import re
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import streamlit as st
from groq import Groq
from PIL import Image
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT

st.set_page_config(
    page_title="EdgeGuard AI | RCA & CAPA Copilot",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------- Streamlit version compatibility -----------------------
def _stretch_kwargs(func):
    """Newer Streamlit uses width="stretch"; older versions use use_container_width=True."""
    try:
        if "width" in inspect.signature(func).parameters:
            return {"width": "stretch"}
    except (TypeError, ValueError):
        pass
    return {"use_container_width": True}


BTN_W = _stretch_kwargs(st.button)
DL_W = _stretch_kwargs(st.download_button)

# ----------------------- Static data -----------------------
PROCESS_STAGES = [
    "Raw Steel Receipt & Incoming Inspection",
    "Slitting / Coil Preparation",
    "Stamping & Perforation",
    "Deburring, Washing & Cleaning",
    "Heat Treatment & Hardening",
    "Electroplating",
    "Printing / Marking",
    "Strip Qualifying & In-process Inspection",
    "Rough Grinding",
    "Finish Grinding & Honing",
    "Edge Cleaning / Preparation",
    "Sputtering (Cr/Pt Coating)",
    "PTFE Polymer Coating",
    "Sintering / Curing",
    "Final Optical Inspection & Performance Testing",
    "Blade Wrapping / Dispenser Loading",
    "Cellophane / Cartoning / Packing",
    "Finished Goods Storage & Dispatch",
    "Other / Support Process",
]

PROBLEM_TYPES = [
    "Cutting edge / sharpness / micro-chipping",
    "Shaving smoothness / high initial cutting force",
    "Burr / punching / perforation defect",
    "Punching count / blades per kg / yield variation",
    "Hardness / heat-treatment variation",
    "Flatness / camber / dimensional variation",
    "Grinding / honing marks or geometry variation",
    "Coating thickness / adhesion / coverage",
    "Sputtering / PTFE / sintering defect",
    "Corrosion / rust / staining",
    "Printing / marking / traceability issue",
    "Final inspection / test failure",
    "Wrapping / dispenser / one-tuck issue",
    "Packaging / cellophane / carton defect",
    "Raw material / steel quality issue",
    "Machine breakdown / tooling / die wear",
    "Process control / SOP / parameter deviation",
    "Measurement / gauge / laboratory issue",
    "Scrap / rework / material loss",
    "Customer complaint / field failure",
    "Other (describe below)",
]

SIX_M = ["Man", "Machine", "Material", "Method", "Measurement", "Mother Nature"]
SIX_M_LABELS = {
    "Man": "Man (Operator)",
    "Machine": "Machine (Equipment)",
    "Material": "Material (Steel / Coating)",
    "Method": "Method (Process / SOP)",
    "Measurement": "Measurement (QC / Gauges)",
    "Mother Nature": "Environment",
}

SAMPLE_DEFECT = (
    "Micro-chipping (5–12 microns) detected on the cutting edge after finish grinding "
    "on Line 2, causing 3.2% batch rejection and high initial cutting force (>45 g)."
)

THEMES = {
    "Dark": {
        "bg": "#060A11", "panel": "#0D1624", "panel-alt": "#111D2E", "input": "#0A1320",
        "line": "rgba(120,165,205,.24)", "text": "#E6EEF7", "muted": "#93A7BD",
        "cyan": "#22D3EE", "blue": "#3B82F6", "amber": "#FBBF24", "grid": "rgba(34,211,238,.055)",
        "glow": "rgba(34,211,238,.12)",
    },
    "Light": {
        "bg": "#E9EFF6", "panel": "#FFFFFF", "panel-alt": "#F1F5F9", "input": "#FFFFFF",
        "line": "rgba(15,42,67,.20)", "text": "#0F1E30", "muted": "#475A70",
        "cyan": "#0284C7", "blue": "#1D4ED8", "amber": "#B45309", "grid": "rgba(2,132,199,.07)",
        "glow": "rgba(2,132,199,.10)",
    },
}


# ----------------------- Blade artwork (inline SVG → data URI) -----------------------
def blade_svg(dark=False):
    """Double-edge razor blade: centre slot, two side holes, bevelled sharp edges, engraved name."""
    if dark:
        stops = ["#cfd9e4", "#7f90a3", "#b9c6d4", "#63758a", "#9fb0c2"]
    else:
        stops = ["#ffffff", "#aebccb", "#eef4fa", "#8a9aad", "#d6e0ea"]
    body = (
        "M18,10 H382 A8,8 0 0 1 390,18 V192 A8,8 0 0 1 382,200 H18 A8,8 0 0 1 10,192 "
        "V18 A8,8 0 0 1 18,10 Z"
    )
    slot = "M155,90 H245 A15,15 0 0 1 245,120 H155 A15,15 0 0 1 155,90 Z"
    hole_l = "M78,105 a12,12 0 1,0 24,0 a12,12 0 1,0 -24,0 Z"
    hole_r = "M298,105 a12,12 0 1,0 24,0 a12,12 0 1,0 -24,0 Z"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 210" width="400" height="210">
<defs>
<linearGradient id="steel" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="{stops[0]}"/><stop offset=".28" stop-color="{stops[1]}"/>
<stop offset=".5" stop-color="{stops[2]}"/><stop offset=".74" stop-color="{stops[3]}"/>
<stop offset="1" stop-color="{stops[4]}"/>
</linearGradient>
<linearGradient id="bevelT" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#ffffff" stop-opacity=".95"/><stop offset=".55" stop-color="#9fb4c8" stop-opacity=".55"/>
<stop offset="1" stop-color="#4a5c70" stop-opacity=".55"/>
</linearGradient>
<linearGradient id="bevelB" x1="0" y1="1" x2="0" y2="0">
<stop offset="0" stop-color="#ffffff" stop-opacity=".95"/><stop offset=".55" stop-color="#9fb4c8" stop-opacity=".55"/>
<stop offset="1" stop-color="#4a5c70" stop-opacity=".55"/>
</linearGradient>
<clipPath id="clip"><path d="{body}"/></clipPath>
</defs>
<path d="{body} {slot} {hole_l} {hole_r}" fill="url(#steel)" fill-rule="evenodd" stroke="#4b5d70" stroke-width="1.4"/>
<g clip-path="url(#clip)">
<rect x="10" y="10" width="380" height="22" fill="url(#bevelT)"/>
<rect x="10" y="178" width="380" height="22" fill="url(#bevelB)"/>
<rect x="10" y="10" width="380" height="2.2" fill="#22d3ee" opacity=".95"/>
<rect x="10" y="197.8" width="380" height="2.2" fill="#22d3ee" opacity=".95"/>
<path d="M-20,210 L120,-10 L150,-10 L10,210 Z" fill="#ffffff" opacity=".16"/>
</g>
<path d="{slot}" fill="none" stroke="#3f5064" stroke-width="1"/>
<path d="{hole_l}" fill="none" stroke="#3f5064" stroke-width="1"/>
<path d="{hole_r}" fill="none" stroke="#3f5064" stroke-width="1"/>
<text x="200" y="60" text-anchor="middle" font-family="Chakra Petch,Segoe UI,Arial,sans-serif" font-size="11" font-weight="700" letter-spacing="3.2" fill="#2a3b4e" opacity=".85">DOUBLE EDGE  STAINLESS</text>
<text x="200.8" y="158.8" text-anchor="middle" font-family="Chakra Petch,Segoe UI,Arial,sans-serif" font-size="27" font-weight="700" letter-spacing="3" fill="#ffffff" opacity=".7">EdgeGuard AI</text>
<text x="200" y="158" text-anchor="middle" font-family="Chakra Petch,Segoe UI,Arial,sans-serif" font-size="27" font-weight="700" letter-spacing="3" fill="#17304a">EdgeGuard AI</text>
</svg>"""


def blade_uri(dark=False):
    return "data:image/svg+xml;base64," + base64.b64encode(blade_svg(dark).encode("utf-8")).decode("ascii")


BLADE_LIGHT_URI = blade_uri(False)
BLADE_DARK_URI = blade_uri(True)

# ----------------------- Small HTML helpers (all dynamic text is escaped) -----------------------
def esc(value):
    return html.escape(str(value), quote=True)


def text_html(value):
    return esc(value).replace("\n", "<br>")


def ul_html(items):
    items = [i for i in items if str(i).strip()]
    if not items:
        return "<p class='empty'>No items returned.</p>"
    return "<ul class='bul'>" + "".join(f"<li>{text_html(i)}</li>" for i in items) + "</ul>"


def panel_html(title, inner):
    return f"<div class='panel'><div class='panel-in'><h3>{esc(title)}</h3>{inner}</div></div>"


def kv_html(label, value):
    return f"<div class='kv'><span class='k'>{esc(label)}</span><span class='v'>{esc(value)}</span></div>"


def chain_html(items):
    items = [i for i in items if str(i).strip()]
    if not items:
        return "<p class='empty'>No items returned.</p>"
    out = ["<ol class='chain'>"]
    for n, item in enumerate(items, 1):
        last = " root" if n == len(items) else ""
        out.append(f"<li class='step{last}'><span class='node'>{n}</span><div class='step-body'>{text_html(item)}</div></li>")
    out.append("</ol>")
    return "".join(out)


def severity_class(severity):
    s = str(severity).lower()
    if s.startswith("critical"):
        return "crit"
    if s.startswith("major"):
        return "maj"
    return "min"


# ----------------------- Sidebar -----------------------
def get_secret_key():
    try:
        return str(st.secrets["GROQ_API_KEY"]).strip()
    except Exception:  # no secrets.toml, or key missing
        return ""


st.session_state.setdefault("defect_input", "")

with st.sidebar:
    st.markdown(
        f"<div class='side-brand'><img src='{BLADE_LIGHT_URI}' alt=''><div><b>EdgeGuard AI</b>"
        "<span>Blade RCA and CAPA copilot</span></div></div>",
        unsafe_allow_html=True,
    )
    theme_mode = st.radio("Display theme", ["Dark", "Light"], horizontal=True, index=0)
    api_key = get_secret_key()
    if not api_key:
        api_key = st.text_input("Groq API Key", type="password", placeholder="Paste your gsk_ key").strip()

    st.divider()
    stage = st.selectbox("Blade manufacturing process", PROCESS_STAGES, index=9)
    problem_type = st.selectbox("Problem / defect category", PROBLEM_TYPES, index=0)
    severity = st.selectbox(
        "Severity", ["Critical (Line Stop)", "Major (Batch Quarantine)", "Minor (Process Drift)"], index=1
    )
    st.caption(
        "Select the process where the defect was detected. If the defect relates to another operation, "
        "choose Other / Support Process."
    )
    st.divider()
    if st.button("Load sample blade defect", **BTN_W):
        st.session_state["defect_input"] = SAMPLE_DEFECT

# ----------------------- Theme + CSS -----------------------
T = THEMES[theme_mode]
VARS_CSS = ":root{color-scheme:%s;%s}" % (
    "light" if theme_mode == "Light" else "dark",
    "".join(f"--{k}:{v};" for k, v in T.items()),
)

STATIC_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@500;600;700&family=IBM+Plex+Sans:wght@400;500;600&display=swap');
.stApp{background:radial-gradient(1100px 520px at 88% -8%,var(--glow),transparent 62%),linear-gradient(var(--grid) 1px,transparent 1px) 0 0/38px 38px,linear-gradient(90deg,var(--grid) 1px,transparent 1px) 0 0/38px 38px,var(--bg);color:var(--text);font-family:'IBM Plex Sans','Segoe UI',Arial,sans-serif}
[data-testid="stAppViewContainer"],[data-testid="stHeader"]{background:transparent}
.block-container{padding-top:2.4rem;max-width:1280px}
.stApp h1,.stApp h2,.stApp h3,.stApp h4{font-family:'Chakra Petch','Segoe UI',Arial,sans-serif;color:var(--text);letter-spacing:.2px}
.stApp p,.stApp li,.stApp label,.stApp [data-testid="stMarkdownContainer"]{color:var(--text)}
.stCaption,[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{color:var(--muted) !important}
hr{border-color:var(--line) !important}
[data-testid="stSidebar"]{background:var(--panel);border-right:1px solid var(--line)}
.side-brand{display:flex;align-items:center;gap:12px;margin:2px 0 14px 0}
.side-brand img{width:62px;height:auto;filter:drop-shadow(0 4px 8px rgba(0,0,0,.45))}
.side-brand b{display:block;font-family:'Chakra Petch',sans-serif;font-size:1.25rem;color:var(--text)}
.side-brand span{display:block;font-size:.78rem;color:var(--muted)}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,[data-baseweb="select"]>div{background:var(--input) !important;color:var(--text) !important;border:1px solid var(--line) !important;border-radius:4px !important}
[data-testid="stTextArea"] textarea:focus,[data-testid="stTextInput"] input:focus{border-color:var(--cyan) !important;box-shadow:0 0 0 1px var(--cyan),0 0 14px var(--glow) !important}
[data-baseweb="select"] *{color:var(--text)}
[data-baseweb="popover"] [data-baseweb="menu"],[data-baseweb="popover"] ul{background:var(--panel-alt) !important}
[data-baseweb="option"],[data-baseweb="popover"] li{color:var(--text) !important;background:transparent !important}
[data-baseweb="option"]:hover,[data-baseweb="popover"] li:hover{background:var(--glow) !important}
.stButton>button,.stDownloadButton>button{border-radius:0;font-weight:600;padding:.62rem 1rem;clip-path:polygon(0 0,calc(100% - 12px) 0,100% 12px,100% 100%,12px 100%,0 calc(100% - 12px));transition:filter .15s,transform .15s}
.stButton>button{background:var(--panel-alt);border:1px solid var(--cyan);color:var(--text)}
.stButton>button[kind="primary"],button[data-testid="stBaseButton-primary"]{background:linear-gradient(100deg,#0891b2,#2563eb);border:1px solid #67e8f9;box-shadow:inset 0 0 18px rgba(103,232,249,.35);min-height:3.1rem;font-size:1.02rem}
.stButton>button[kind="primary"] p,button[data-testid="stBaseButton-primary"] p{color:#fff !important;font-weight:700}
.stDownloadButton>button{background:var(--panel-alt);border:1px solid var(--cyan);color:var(--text);min-height:2.9rem}
.stButton>button:hover,.stDownloadButton>button:hover{filter:brightness(1.18);transform:translateY(-1px);border-color:var(--cyan)}
.stButton>button:focus-visible,.stDownloadButton>button:focus-visible{outline:2px solid var(--cyan);outline-offset:2px}
.stTabs [data-baseweb="tab-list"]{gap:6px;background:var(--panel-alt);padding:6px;border:1px solid var(--line)}
.stTabs [data-baseweb="tab"]{color:var(--muted) !important;font-weight:600;border-radius:0;padding:.5rem 1rem}
.stTabs [aria-selected="true"]{color:var(--text) !important;background:var(--glow) !important}
.stTabs [data-baseweb="tab-highlight"]{background:var(--cyan) !important;height:3px}
.stTabs [data-baseweb="tab-border"]{background:transparent !important}
[data-testid="stExpander"]{border:1px solid var(--line);background:var(--panel);border-radius:0}
[data-testid="stExpander"] summary p{color:var(--text)}
.hero{position:relative;display:flex;align-items:center;justify-content:space-between;gap:24px;min-height:236px;padding:30px 36px;margin:0 0 24px 0;overflow:hidden;background:linear-gradient(120deg,#04070d 0%,#0a1b30 58%,#0e3a5c 100%);clip-path:polygon(0 0,calc(100% - 34px) 0,100% 34px,100% 100%,34px 100%,0 calc(100% - 34px))}
.hero::before{content:"";position:absolute;inset:0;background:linear-gradient(rgba(34,211,238,.07) 1px,transparent 1px) 0 0/30px 30px,linear-gradient(90deg,rgba(34,211,238,.07) 1px,transparent 1px) 0 0/30px 30px;pointer-events:none}
.hero::after{content:"";position:absolute;left:0;right:0;bottom:0;height:3px;background:linear-gradient(90deg,#22d3ee,#3b82f6 55%,transparent)}
.hero-copy{position:relative;z-index:2;max-width:560px}
.hero h1{margin:0;font-size:3rem;line-height:1.05;font-weight:700;letter-spacing:1px;color:#fff !important;text-shadow:0 0 28px rgba(34,211,238,.45)}
.hero .lead{margin:12px 0 18px 0;font-size:1.05rem;line-height:1.5;color:#c9def0 !important}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chips span{padding:5px 12px;font-size:.82rem;font-weight:600;color:#bff3ff;border:1px solid rgba(103,232,249,.5);background:rgba(8,145,178,.18);clip-path:polygon(0 0,calc(100% - 8px) 0,100% 8px,100% 100%,8px 100%,0 calc(100% - 8px))}
.hero-scene{position:relative;z-index:1;flex:0 0 380px;height:232px;perspective:1000px}
.stack{position:absolute;inset:0;transform-style:preserve-3d;transform:rotateX(58deg) rotateZ(-34deg);animation:drift 11s ease-in-out infinite}
.blade{position:absolute;width:260px;left:46px;top:62px;filter:drop-shadow(0 22px 16px rgba(0,0,0,.6))}
.b2{transform:translateZ(0);opacity:.92}
.b1{transform:translate(44px,-30px) translateZ(52px)}
@keyframes drift{0%,100%{transform:rotateX(58deg) rotateZ(-34deg)}50%{transform:rotateX(49deg) rotateZ(-27deg)}}
@media (prefers-reduced-motion:reduce){.stack{animation:none}}
@media (max-width:900px){.hero{flex-direction:column;align-items:flex-start}.hero-scene{flex:0 0 190px;width:100%;height:190px}.hero h1{font-size:2.3rem}}
.panel{padding:1px;margin:10px 0;background:linear-gradient(135deg,var(--cyan),var(--line) 38%,var(--line));clip-path:polygon(0 0,calc(100% - 18px) 0,100% 18px,100% 100%,18px 100%,0 calc(100% - 18px))}
.panel-in{background:var(--panel);padding:18px 22px;clip-path:polygon(0 0,calc(100% - 17px) 0,100% 17px,100% 100%,17px 100%,0 calc(100% - 17px))}
.panel-in h3{margin:0 0 10px 0;font-size:1.12rem;font-weight:600;color:var(--text) !important}
.panel-in p,.panel-in li{color:var(--text) !important;line-height:1.55}
.panel-in .muted{color:var(--muted) !important;font-size:.88rem}
.panel-in .empty{color:var(--muted) !important;font-style:italic}
.bul{margin:0;padding-left:1.1rem}
.bul li{margin:5px 0}
.bul li::marker{color:var(--cyan)}
.kv{display:flex;justify-content:space-between;gap:16px;padding:7px 0;border-bottom:1px solid var(--line)}
.kv:last-of-type{border-bottom:0}
.kv .k{color:var(--muted);font-size:.86rem;flex:0 0 auto}
.kv .v{color:var(--text);font-weight:600;text-align:right}
.stats{display:grid;grid-template-columns:1.2fr 1.2fr .8fr;gap:12px;margin:6px 0 16px 0}
.stat{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--cyan);padding:12px 16px}
.stat .k{display:block;font-size:.8rem;color:var(--muted)}
.stat .v{display:block;margin-top:3px;font-size:1.02rem;font-weight:600;color:var(--text);line-height:1.3}
.stat.crit{border-left-color:#ef4444}.stat.maj{border-left-color:var(--amber)}.stat.min{border-left-color:var(--cyan)}
@media (max-width:800px){.stats{grid-template-columns:1fr}}
.chain{list-style:none;margin:0;padding:0}
.step{position:relative;display:flex;gap:14px;padding:0 0 16px 0}
.step:not(:last-child)::before{content:"";position:absolute;left:14px;top:30px;bottom:0;width:2px;background:linear-gradient(var(--cyan),var(--line))}
.node{flex:0 0 30px;height:30px;display:flex;align-items:center;justify-content:center;font-family:'Chakra Petch',sans-serif;font-weight:700;color:#04121c;background:var(--cyan);clip-path:polygon(50% 0,100% 25%,100% 75%,50% 100%,0 75%,0 25%)}
.step.root .node{background:var(--amber)}
.step-body{color:var(--text);line-height:1.5;padding-top:3px}
.sheet{padding:10px;background:#dfe7ef;border:1px solid var(--line)}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
@media (max-width:900px){.grid3{grid-template-columns:1fr}}
"""

st.markdown(f"<style>{VARS_CSS}{STATIC_CSS}</style>", unsafe_allow_html=True)

st.markdown(
    "<div class='hero'><div class='hero-copy'><h1>EdgeGuard AI</h1>"
    "<p class='lead'>Describe a blade defect and get the root cause analysis, 6M fishbone and a finished "
    "CAPA report, without hours of brainstorming.</p>"
    "<div class='chips'><span>6M fishbone</span><span>5-Whys</span><span>ISO 9001 CAPA</span>"
    "<span>Editable Word report</span></div></div>"
    "<div class='hero-scene'><div class='stack'>"
    f"<img class='blade b2' src='{BLADE_DARK_URI}' alt='Double edge razor blade'>"
    f"<img class='blade b1' src='{BLADE_LIGHT_URI}' alt='EdgeGuard AI double edge razor blade'>"
    "</div></div></div>",
    unsafe_allow_html=True,
)


# ----------------------- Diagram image for preview / PNG / Word -----------------------
def draw_a4_fishbone(defect_title, stage, fishbone_data):
    fig, ax = plt.subplots(figsize=(11.69, 8.27), dpi=250)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 70)
    ax.axis("off")
    ax.add_patch(patches.Rectangle((1.5, 1.5), 97, 67, linewidth=1.5, edgecolor="#1e293b", facecolor="none"))
    ax.add_patch(patches.Rectangle((1.5, 62.5), 97, 6, linewidth=1, edgecolor="#1e293b", facecolor="#102a43"))
    # small double-edge blade mark in the header
    ax.add_patch(patches.FancyBboxPatch((3.2, 63.7), 7.4, 3.6, boxstyle="round,pad=0.0,rounding_size=0.3",
                                        linewidth=0.8, edgecolor="#64748b", facecolor="#cbd5e1"))
    ax.add_patch(patches.FancyBboxPatch((5.4, 64.9), 3.0, 1.2, boxstyle="round,pad=0.0,rounding_size=0.6",
                                        linewidth=0, facecolor="#102a43"))
    ax.add_patch(patches.Rectangle((3.2, 63.7), 7.4, 0.35, facecolor="#22d3ee", linewidth=0))
    ax.add_patch(patches.Rectangle((3.2, 66.95), 7.4, 0.35, facecolor="#22d3ee", linewidth=0))
    ax.text(12.0, 65.5, "EdgeGuard AI  |  ISHIKAWA (6M) ROOT CAUSE FISHBONE", color="white", fontsize=12,
            weight="bold", va="center")
    ax.text(96.5, 65.5, f"{stage} | {datetime.now():%Y-%m-%d}", color="#bae6fd", fontsize=8, ha="right", va="center")
    y = 33.5
    ax.annotate("", xy=(77, y), xytext=(6, y), arrowprops=dict(arrowstyle="->", lw=3, color="#102a43"))
    head = patches.FancyBboxPatch((77.5, 25.5), 19, 16, boxstyle="round,pad=.5", linewidth=2,
                                  edgecolor="#b91c1c", facecolor="#fff1f2")
    ax.add_patch(head)
    ax.text(87, 39, "EFFECT / DEFECT", color="#b91c1c", fontsize=8, weight="bold", ha="center")
    lines, curr = [], ""
    for word in str(defect_title).split():
        if not curr:
            curr = word
        elif len(curr + " " + word) <= 23:
            curr = curr + " " + word
        else:
            lines.append(curr)
            curr = word
    if curr:
        lines.append(curr)
    ax.text(87, 32, "\n".join(lines[:5]), color="#142238", fontsize=8.5, weight="bold", ha="center", va="center")
    categories = [
        ("Man", "Man (Operator)", 24, 56, 15, True),
        ("Machine", "Machine (Equipment)", 47, 56, 38, True),
        ("Material", "Material (Steel / Coating)", 70, 56, 61, True),
        ("Method", "Method (Process / SOP)", 24, 11, 15, False),
        ("Measurement", "Measurement (QC / Gauges)", 47, 11, 38, False),
        ("Mother Nature", "Environment", 70, 11, 61, False),
    ]
    for key, label, xt, yt, xs, top in categories:
        ax.plot([xt, xs], [yt, y], color="#0284c7", lw=2)
        py = yt + (0.8 if top else -3.8)
        ax.add_patch(patches.FancyBboxPatch((xt - 9.5, py), 19, 3.2, boxstyle="round,pad=.25",
                                            edgecolor="#0369a1", facecolor="#e0f2fe"))
        ax.text(xt, py + 1.6, label, color="#0c4a6e", fontsize=7.3, weight="bold", ha="center", va="center")
        causes = fishbone_data.get(key, [])
        for idx, cause in enumerate(causes[:3]):
            frac = [0.30, 0.62, 0.88][idx]
            rx, ry = xt + frac * (xs - xt), yt + frac * (y - yt)
            ax.plot([rx - 13.5, rx], [ry, ry], color="#64748b", lw=1)
            txt = str(cause)
            if len(txt) > 34:
                txt = txt[:31] + "..."
            ax.text(rx - .4, ry + .35 if top else ry - .35, "• " + txt, color="#24364b", fontsize=6.5,
                    ha="right", va="bottom" if top else "top")
    ax.text(3.5, 3, "EdgeGuard AI | 6M cause categories | Review and validate causes with process owners",
            color="#64748b", fontsize=7)
    out = io.BytesIO()
    plt.savefig(out, format="png", dpi=250, bbox_inches="tight", pad_inches=.1)
    plt.close(fig)
    out.seek(0)
    return out.getvalue()


# ----------------------- Word formatting helpers -----------------------
def shade_cell(cell, fill):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tc_pr = cell._tc.get_or_add_tcPr()
    for old in tc_pr.findall(qn("w:shd")):
        tc_pr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    # Schema order: shd must come before vAlign, otherwise Word may flag the file.
    v_align = tc_pr.find(qn("w:vAlign"))
    if v_align is not None:
        v_align.addprevious(shd)
    else:
        tc_pr.append(shd)


def set_cell_text(cell, text, bold=False, color="142238", size=9):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(str(text))
    r.bold = bold
    r.font.name = "Aptos"
    r.font.size = Pt(size)
    r.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    return p


def add_fishbone_page(doc, defect_desc, stage, fishbone, fishbone_png):
    """Place the exact same rendered fishbone graphic used by the Streamlit preview,
    followed by a Word-native, editable cause register."""
    with Image.open(io.BytesIO(fishbone_png)) as im:
        w_px, h_px = im.size
    # Fit inside the landscape A4 printable area so the picture never spills to a blank page.
    pic_width = min(10.7, 7.1 * w_px / h_px)

    image_paragraph = doc.add_paragraph()
    image_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    image_paragraph.paragraph_format.space_before = Pt(0)
    image_paragraph.paragraph_format.space_after = Pt(0)
    image_paragraph.add_run().add_picture(io.BytesIO(fishbone_png), width=Inches(pic_width))

    doc.add_page_break()
    reg_heading = doc.add_paragraph()
    reg_heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    reg_run = reg_heading.add_run("EDITABLE 6M CAUSE REGISTER")
    reg_run.bold = True
    reg_run.font.size = Pt(14)
    reg_run.font.color.rgb = RGBColor(15, 42, 67)

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    mr = meta.add_run(f"Process: {stage}    |    Problem: {defect_desc}    |    Date: {datetime.now():%d-%b-%Y}")
    mr.font.size = Pt(8)
    mr.font.color.rgb = RGBColor(2, 132, 199)

    labels = [(SIX_M_LABELS[k], k) for k in SIX_M]
    table = doc.add_table(rows=1, cols=2)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_cell_text(table.cell(0, 0), "6M Category", True, "FFFFFF", 9)
    set_cell_text(table.cell(0, 1), "Possible Causes / Investigation Points (editable)", True, "FFFFFF", 9)
    shade_cell(table.cell(0, 0), "164E73")
    shade_cell(table.cell(0, 1), "164E73")

    for label, key in labels:
        cells = table.add_row().cells
        set_cell_text(cells[0], label, True, "0C4A6E", 9)
        shade_cell(cells[0], "DCEFFA")
        causes = fishbone.get(key, []) or ["Add investigation cause here"]
        set_cell_text(cells[1], "\n".join(f"• {cause}" for cause in causes), False, "1F2937", 9)

    note = doc.add_paragraph(
        "Note: The fishbone graphic above matches the application preview. "
        "Edit individual cause statements in this register; update and regenerate "
        "the report if you want the graphic itself to reflect those edits. "
        "Validate suspected causes with actual process evidence before confirming root cause."
    )
    note.paragraph_format.space_before = Pt(6)
    for run in note.runs:
        run.italic = True
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor(90, 100, 115)


def build_a4_word_report(data, stage, defect_desc, problem_type, fishbone_png):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
    sec.top_margin = Inches(.55)
    sec.bottom_margin = Inches(.55)
    sec.left_margin = Inches(.6)
    sec.right_margin = Inches(.6)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = title.add_run("CORRECTIVE & PREVENTIVE ACTION (CAPA) REPORT")
    tr.bold = True
    tr.font.size = Pt(16)
    tr.font.color.rgb = RGBColor(15, 42, 67)
    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sr = sub.add_run("ISO 9001:2015 | Razor Blade Manufacturing | EdgeGuard AI")
    sr.font.size = Pt(9)
    sr.font.color.rgb = RGBColor(2, 132, 199)

    meta = doc.add_table(rows=4, cols=4)
    meta.style = "Table Grid"
    rows = [
        ("Document ID", f"CAPA-{datetime.now():%Y%m%d-%H%M}", "Date", f"{datetime.now():%d-%b-%Y}"),
        ("Process Stage", stage, "Problem Type", problem_type),
        ("Severity", data.get("severity", "Major"), "Department", "QC / QA & QMS"),
        ("Status", "Open – Investigation / containment", "Prepared by", "________________"),
    ]
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            set_cell_text(meta.cell(ri, ci), val, bold=(ci in (0, 2)), size=8)
            if ci in (0, 2):
                shade_cell(meta.cell(ri, ci), "E8F1F8")

    def section(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(11)
        r.font.color.rgb = RGBColor(3, 105, 161)

    section("1. NON-CONFORMANCE / DEFECT DESCRIPTION")
    p = doc.add_paragraph(defect_desc)
    p.paragraph_format.space_after = Pt(3)
    for r in p.runs:
        r.font.size = Pt(9)

    section("2. IMMEDIATE CONTAINMENT ACTION (0–24 HOURS)")
    for item in data.get("containment", []):
        p = doc.add_paragraph(str(item), style="List Bullet")
        for r in p.runs:
            r.font.size = Pt(9)

    section("3. 5-WHYS ROOT CAUSE DRILL-DOWN")
    wt = doc.add_table(rows=1, cols=2)
    wt.style = "Table Grid"
    set_cell_text(wt.cell(0, 0), "Step", True, "FFFFFF", 9)
    set_cell_text(wt.cell(0, 1), "Investigation Finding", True, "FFFFFF", 9)
    shade_cell(wt.cell(0, 0), "164E73")
    shade_cell(wt.cell(0, 1), "164E73")
    for i, finding in enumerate(data.get("five_whys", []), 1):
        cells = wt.add_row().cells
        set_cell_text(cells[0], f"Why #{i}", True, size=8)
        set_cell_text(cells[1], finding, size=8)

    section("4. CORRECTIVE & PREVENTIVE ACTION PLAN")
    ct = doc.add_table(rows=1, cols=3)
    ct.style = "Table Grid"
    for i, h in enumerate(["Action Type", "Action Description", "Owner / Target"]):
        set_cell_text(ct.cell(0, i), h, True, "FFFFFF", 8)
        shade_cell(ct.cell(0, i), "164E73")
    action_rows = [
        ("Corrective Action", data.get("corrective_action", ""), "Process & QC Engineer / 48 hours"),
        ("Preventive Action", data.get("preventive_action", ""), "QMS & Production / 7 days"),
        ("Effectiveness Verification", data.get("verification", ""), "QC / QA / 30 days"),
    ]
    for vals in action_rows:
        cells = ct.add_row().cells
        for i, val in enumerate(vals):
            set_cell_text(cells[i], val, bold=(i == 0), size=8)

    section("5. QMS APPROVAL & SIGN-OFF")
    stbl = doc.add_table(rows=2, cols=3)
    stbl.style = "Table Grid"
    for i, role in enumerate(["Prepared By (QC)", "Reviewed By (Production)", "Approved By (QMS)"]):
        set_cell_text(stbl.cell(0, i), role, True, size=8)
        set_cell_text(stbl.cell(1, i), "Signature / Date: __________________", size=8)

    # Landscape fishbone page: the same graphic as the Streamlit preview.
    sec2 = doc.add_section()
    sec2.orientation = WD_ORIENT.LANDSCAPE
    sec2.page_width, sec2.page_height = Inches(11.69), Inches(8.27)
    sec2.top_margin = Inches(.4)
    sec2.bottom_margin = Inches(.4)
    sec2.left_margin = Inches(.45)
    sec2.right_margin = Inches(.45)
    add_fishbone_page(doc, defect_desc, stage, data.get("fishbone", {}), fishbone_png)

    out = io.BytesIO()
    doc.save(out)
    out.seek(0)
    return out.getvalue()


# ----------------------- AI response handling -----------------------
def parse_json_loose(text):
    """Parse JSON even if the model wraps it in code fences or adds stray text."""
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise


def as_list(value):
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, dict):
        return [f"{k}: {v}" for k, v in value.items()]
    if isinstance(value, (list, tuple)):
        return [str(v) for v in value if str(v).strip()]
    return [str(value)]


def as_text(value):
    if isinstance(value, (list, tuple)):
        return "\n".join(str(v) for v in value)
    if isinstance(value, dict):
        return "\n".join(f"{k}: {v}" for k, v in value.items())
    return "" if value is None else str(value)


def normalize_result(parsed, severity_value):
    """Make the model output safe for the diagram, Word report and UI whatever shape it returns."""
    if not isinstance(parsed, dict):
        raise ValueError("The AI response was not a JSON object.")
    fishbone_raw = parsed.get("fishbone")
    if not isinstance(fishbone_raw, dict):
        fishbone_raw = {}
    fishbone = {}
    for key in SIX_M:
        raw = fishbone_raw.get(key)
        if raw is None and key == "Mother Nature":
            raw = fishbone_raw.get("Environment")
        fishbone[key] = as_list(raw)
    return {
        "containment": as_list(parsed.get("containment")),
        "five_whys": as_list(parsed.get("five_whys")),
        "fishbone": fishbone,
        "corrective_action": as_text(parsed.get("corrective_action")),
        "preventive_action": as_text(parsed.get("preventive_action")),
        "verification": as_text(parsed.get("verification")),
        "severity": severity_value,
    }


SYSTEM_PROMPT = """
You are a senior QC/QA, process engineering and QMS specialist in a double-edge razor blade manufacturing plant.
Return ONLY valid JSON with this schema:
{
 "containment": ["..."],
 "five_whys": ["Why 1...", "Why 2...", "Why 3...", "Why 4...", "Why 5 (probable root cause)..."],
 "fishbone": {
  "Man": ["..."], "Machine": ["..."], "Material": ["..."],
  "Method": ["..."], "Measurement": ["..."], "Mother Nature": ["..."]
 },
 "corrective_action": "...", "preventive_action": "...", "verification": "..."
}
Provide 2-4 concise, technically relevant possible causes for EACH 6M category. Keep fishbone causes short enough to fit a diagram, but meaningful.
Use the selected process and problem category to tailor analysis to razor blade manufacture. Consider relevant operations such as steel receipt/slitting, stamping/perforation, deburring, heat treatment, electroplating, printing, strip qualifying, grinding/honing, sputtering, PTFE coating, sintering, final inspection, wrapping and packing.
Do not invent measurements, test results, confirmed facts, or a definitive root cause. Clearly frame unverified causes as hypotheses to be checked. Include evidence-based containment, corrective action, prevention and effectiveness checks.
"""

# ----------------------- Main form -----------------------
left, right = st.columns([1.45, 1])
with left:
    defect_input = st.text_area(
        "Describe the non-conformance / shop-floor defect",
        key="defect_input",
        height=150,
        placeholder="Example: Uneven PTFE coating thickness on Batch B-109 is causing high initial cutting force (>45 g)...",
    )
with right:
    scope = (
        kv_html("Process", stage) + kv_html("Problem type", problem_type) + kv_html("Severity", severity)
        + "<p class='muted'>AI-generated causes are hypotheses. Confirm them with process data, inspection and team investigation.</p>"
    )
    st.markdown(panel_html("Investigation scope", scope), unsafe_allow_html=True)

generate_clicked = st.button("Generate root cause analysis and CAPA report", type="primary", **BTN_W)

if generate_clicked:
    if not api_key:
        st.error("Add your GROQ_API_KEY in Streamlit Secrets or enter it in the sidebar.")
    elif not defect_input.strip():
        st.warning("Enter a defect description first.")
    else:
        with st.spinner("Investigating the selected blade process and preparing the RCA / CAPA report..."):
            try:
                client = Groq(api_key=api_key)
                user_msg = (
                    f"Manufacturing stage: {stage}\nProblem type: {problem_type}\nSeverity: {severity}\n"
                    f"Defect description: {defect_input}\n"
                    "Prepare a practical, evidence-based investigation suitable for an ISO 9001 CAPA record."
                )
                response = client.chat.completions.create(
                    model="openai/gpt-oss-120b",
                    messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_msg}],
                    temperature=0.2,
                    response_format={"type": "json_object"},
                )
                parsed = normalize_result(parse_json_loose(response.choices[0].message.content), severity)
                png = draw_a4_fishbone(defect_input, stage, parsed["fishbone"])
                docx_bytes = build_a4_word_report(parsed, stage, defect_input, problem_type, png)
                st.session_state["rca_data"] = parsed
                st.session_state["fishbone_png"] = png
                st.session_state["word_bytes"] = docx_bytes
                st.session_state["rca_meta"] = {"stage": stage, "problem_type": problem_type, "defect": defect_input}
            except Exception as exc:
                st.error(f"Analysis failed: {exc}")

# ----------------------- Results -----------------------
if "rca_data" in st.session_state:
    data = st.session_state["rca_data"]
    meta = st.session_state.get("rca_meta", {})
    st.divider()
    st.subheader("Analysis results")
    st.markdown(
        "<div class='stats'>"
        f"<div class='stat'><span class='k'>Process stage</span><span class='v'>{esc(meta.get('stage', '—'))}</span></div>"
        f"<div class='stat'><span class='k'>Problem category</span><span class='v'>{esc(meta.get('problem_type', '—'))}</span></div>"
        f"<div class='stat {severity_class(data.get('severity', ''))}'><span class='k'>Severity</span>"
        f"<span class='v'>{esc(data.get('severity', '—'))}</span></div>"
        "</div>",
        unsafe_allow_html=True,
    )
    d1, d2 = st.columns([1.5, 1])
    with d1:
        st.download_button(
            "Download CAPA report with fishbone (.docx)",
            data=st.session_state["word_bytes"],
            file_name=f"EdgeGuard_CAPA_{datetime.now():%Y%m%d_%H%M}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            **DL_W,
        )
    with d2:
        st.download_button(
            "Download fishbone image (.png)",
            data=st.session_state["fishbone_png"],
            file_name=f"EdgeGuard_Fishbone_{datetime.now():%Y%m%d}.png",
            mime="image/png",
            **DL_W,
        )

    tab1, tab2, tab3 = st.tabs(["6M fishbone", "Containment and 5-Whys", "Corrective and preventive actions"])
    with tab1:
        st.markdown(
            panel_html(
                "6M Ishikawa diagram",
                "<p>The Word report uses this same fishbone graphic. Every cause is also listed in an editable "
                "Word cause register on the next page.</p>",
            ),
            unsafe_allow_html=True,
        )
        st.image(st.session_state["fishbone_png"])
        with st.expander("Review fishbone causes"):
            cards = "".join(
                panel_html(SIX_M_LABELS[k], ul_html(data.get("fishbone", {}).get(k, []))) for k in SIX_M
            )
            st.markdown(f"<div class='grid3'>{cards}</div>", unsafe_allow_html=True)
    with tab2:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(panel_html("Immediate containment", ul_html(data.get("containment", []))), unsafe_allow_html=True)
        with c2:
            st.markdown(panel_html("5-Whys investigation", chain_html(data.get("five_whys", []))), unsafe_allow_html=True)
    with tab3:
        st.markdown(panel_html("Corrective action", f"<p>{text_html(data.get('corrective_action', ''))}</p>"), unsafe_allow_html=True)
        st.markdown(panel_html("Preventive action", f"<p>{text_html(data.get('preventive_action', ''))}</p>"), unsafe_allow_html=True)
        st.markdown(panel_html("Effectiveness verification", f"<p>{text_html(data.get('verification', ''))}</p>"), unsafe_allow_html=True)

st.caption(
    "EdgeGuard AI is a decision-support tool. The investigation team must verify AI-suggested causes "
    "and approve actions using actual plant evidence."
)
