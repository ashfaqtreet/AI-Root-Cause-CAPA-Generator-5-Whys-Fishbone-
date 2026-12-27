import base64
import html
import inspect

import streamlit as st
from groq import Groq
from rca_core import (
    ACTION_FIELDS, ROOT_VERIFIED, SIX_M, SIX_M_LABELS, SYSTEM_PROMPT, action_tracker_csv,
    blank_result, build_case_meta, normalize_result, parse_json_loose,
    review_result, missing_sections, clean_text,
)
from reporting import draw_a4_fishbone, build_a4_word_report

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


def load_example():
    st.session_state["defect_input"] = SAMPLE_DEFECT
    st.session_state["stage_input"] = "Finish Grinding & Honing"
    st.session_state["problem_input"] = PROBLEM_TYPES[0]
    st.session_state["severity_input"] = "Major (Batch Quarantine)"
    st.session_state["case_reference"] = "Illustrative example — not plant data"
    st.session_state["observations_input"] = ""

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
    stage = st.selectbox("Blade manufacturing process", PROCESS_STAGES, index=9, key="stage_input")
    problem_type = st.selectbox("Problem / defect category", PROBLEM_TYPES, index=0, key="problem_input")
    severity = st.selectbox(
        "Severity", ["Critical (Line Stop)", "Major (Batch Quarantine)", "Minor (Process Drift)"], index=1, key="severity_input"
    )
    st.caption(
        "Select the process where the defect was detected. If the defect relates to another operation, "
        "choose Other / Support Process."
    )
    st.divider()
    st.button("Load illustrative blade defect", on_click=load_example, **BTN_W)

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
@media (max-width:900px){.hero{flex-direction:column;align-items:flex-start;gap:8px;padding:22px;min-height:0}.hero-scene{flex:0 0 110px;width:100%;height:110px;overflow:hidden}.blade{width:170px;left:calc(50% - 108px);top:20px}.hero h1{font-size:2.1rem}.hero .lead{font-size:.96rem}}
@media (max-width:600px){.block-container{padding-top:2rem}.hero{padding:18px;margin-bottom:12px}.hero-scene{display:none}.hero h1{font-size:1.8rem}.chips{gap:5px}.chips span{font-size:.73rem;padding:4px 8px}.kv{display:block}.kv .v{display:block;text-align:left}.panel-in{padding:14px}.stTabs [data-baseweb="tab-list"]{overflow-x:auto}.stTabs [data-baseweb="tab"]{white-space:nowrap}}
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
    "<p class='lead'>Describe a blade defect and prepare a 5-Whys investigation, 6M fishbone and "
    "CAPA draft. Review the evidence, assign actions and export an editable report.</p>"
    "<div class='chips'><span>6M fishbone</span><span>5-Whys</span><span>ISO 9001 CAPA</span>"
    "<span>Editable Word report</span></div></div>"
    "<div class='hero-scene'><div class='stack'>"
    f"<img class='blade b2' src='{BLADE_DARK_URI}' alt='Double edge razor blade'>"
    f"<img class='blade b1' src='{BLADE_LIGHT_URI}' alt='EdgeGuard AI double edge razor blade'>"
    "</div></div></div>",
    unsafe_allow_html=True,
)


# ----------------------- Investigation setup -----------------------
st.subheader("1. Investigation setup")
left, right = st.columns([1.45, 1])
with left:
    defect_input = st.text_area(
        "Describe the non-conformance / shop-floor defect",
        key="defect_input",
        height=150,
        max_chars=6000,
        placeholder="What happened, where, when, quantity affected, and the specification or expected condition?",
    )
    reference = st.text_input("Case / batch / machine reference (optional)", key="case_reference", max_chars=180)
    observations = st.text_area(
        "Known observations or inspection results (optional)",
        key="observations_input", height=100, max_chars=6000,
        placeholder="Enter only actual observations, e.g. instrument reading, inspection finding, trial or process record.",
    )
with right:
    scope = (
        kv_html("Process", stage) + kv_html("Problem type", problem_type) + kv_html("Severity", severity)
        + "<p class='muted'>AI-generated causes are hypotheses. Confirm them with process data, inspection and team investigation.</p>"
    )
    st.markdown(panel_html("Investigation scope", scope), unsafe_allow_html=True)
    st.caption("Choose the process, defect category and severity in the sidebar. The reference stays in this session and report; it is not sent as a separate AI field.")

st.caption(
    "AI generation sends the defect, process, severity and observations to Groq. "
    "Remove confidential plant or personal information before using it. Manual mode makes no AI request."
)
if "rca_case" in st.session_state:
    st.caption("Starting another case replaces the current session draft. Export it first if you need to retain it.")

c1, c2 = st.columns([1.4, 1])
with c1:
    generate_clicked = st.button("Generate AI draft", type="primary", **BTN_W)
with c2:
    manual_clicked = st.button("Start manual RCA draft", **BTN_W)


def save_case(data, meta):
    """Render first, then replace the saved snapshot together."""
    png = draw_a4_fishbone(meta["defect"], meta["stage"], data["fishbone"], meta["date"])
    word = build_a4_word_report(data, meta, png)
    st.session_state["rca_case"] = {"data": data, "meta": meta, "png": png, "word": word}


if generate_clicked or manual_clicked:
    if not clean_text(defect_input):
        st.warning("Enter a defect description first.")
    elif generate_clicked and not api_key:
        st.error("Add your GROQ_API_KEY in Streamlit Secrets or enter it in the sidebar, or start a manual draft.")
    else:
        source = "AI-assisted draft (Groq)" if generate_clicked else "Manual investigation draft"
        meta = build_case_meta(stage, problem_type, severity, defect_input, reference, observations, source)
        with st.spinner("Preparing the investigation draft..."):
            try:
                parsed = blank_result(severity)
                if generate_clicked:
                    client = Groq(api_key=api_key, timeout=40, max_retries=1)
                    user_msg = (
                        f"Manufacturing stage: {stage}\nProblem type: {problem_type}\nSeverity: {severity}\n"
                        f"Defect description: {meta['defect']}\n"
                        f"Actual observations (if supplied): {meta['observations'] or 'None supplied'}\n"
                        "Prepare a practical, evidence-based investigation draft suitable for an ISO 9001 CAPA record."
                    )
                    response = client.chat.completions.create(
                        model="openai/gpt-oss-120b",
                        messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_msg}],
                        temperature=0.2,
                        response_format={"type": "json_object"},
                    )
                    parsed = normalize_result(parse_json_loose(response.choices[0].message.content), severity)
                    if (not parsed["five_whys"] and not parsed["containment"]
                            and not any(parsed["fishbone"].values()) and not any(parsed[key] for key, _ in ACTION_FIELDS)):
                        raise ValueError("No usable analysis")
                save_case(parsed, meta)
                st.success("Draft created. Review and save the investigation below.")
            except Exception:
                # Avoid exposing credentials, request contents or raw provider error messages.
                st.error("Could not create the draft. Check the API key, connection or service availability if using AI. You can retry or use manual mode. Any previous saved draft is unchanged.")


# ----------------------- Investigator review and synchronized exports -----------------------
if "rca_case" in st.session_state:
    case = st.session_state["rca_case"]
    data, meta = case["data"], case["meta"]
    case_id = meta["id"]

    st.divider()
    st.subheader("2. Review and validate the investigation")
    st.caption(f"{case_id} | {meta['date']} | {meta['source']}")
    st.markdown(
        "<div class='stats'>"
        f"<div class='stat'><span class='k'>Process stage</span><span class='v'>{esc(meta['stage'])}</span></div>"
        f"<div class='stat'><span class='k'>Problem category</span><span class='v'>{esc(meta['problem_type'])}</span></div>"
        f"<div class='stat {severity_class(data['severity'])}'><span class='k'>Severity</span>"
        f"<span class='v'>{esc(data['severity'])}</span></div></div>",
        unsafe_allow_html=True,
    )
    st.markdown(panel_html("Saved case problem", f"<p>{text_html(meta['defect'])}</p>"), unsafe_allow_html=True)
    if (
        meta["stage"], meta["problem_type"], meta["severity"], meta["defect"],
        meta["reference"], meta["observations"]
    ) != (
        stage, problem_type, severity, clean_text(defect_input),
        clean_text(reference), clean_text(observations)
    ):
        st.warning("Setup fields have changed. The review and exports below still belong to the saved case. Generate or start a new draft to use the changed setup.")

    # Per-case widget keys prevent one investigation from inheriting another's review.
    def review_key(field):
        return f"review::{case_id}::{field}"

    with st.form(f"review_form_{case_id}"):
        st.caption("Edit one item per line for the 5 Whys, possible causes and evidence checks. Save review to update the diagram and every export.")
        a, b, c = st.tabs(["6M causes", "5 Whys & evidence", "CAPA assignments"])
        edited = {"fishbone": {}, "assignments": {}}
        with a:
            for offset in (0, 2, 4):
                cols = st.columns(2)
                for col, key in zip(cols, SIX_M[offset:offset + 2]):
                    with col:
                        edited["fishbone"][key] = st.text_area(
                            SIX_M_LABELS[key], value="\n".join(data["fishbone"].get(key, [])),
                            key=review_key(key), height=110,
                        )
        with b:
            edited["containment"] = st.text_area(
                "Immediate containment", value="\n".join(data["containment"]),
                key=review_key("containment"), height=110,
            )
            edited["five_whys"] = st.text_area(
                "5 Whys causal chain (proposed findings)", value="\n".join(data["five_whys"]),
                key=review_key("five_whys"), height=170,
            )
            edited["suspected_root_cause"] = st.text_area(
                "Suspected root cause", value=data["suspected_root_cause"], key=review_key("suspected"), height=100,
            )
            edited["evidence_to_check"] = st.text_area(
                "Evidence / tests needed to verify candidates", value="\n".join(data["evidence_to_check"]),
                key=review_key("evidence_to_check"), height=120,
            )
            st.markdown("**Investigator's verification record**")
            edited["verified_root_cause"] = st.text_area(
                "Investigator-confirmed cause", value=data["verified_root_cause"], key=review_key("verified_cause"),
                height=100, placeholder="Leave blank until supported by actual findings.",
            )
            edited["verification_evidence"] = st.text_area(
                "Actual supporting evidence / test or record reference", value=data["verification_evidence"],
                key=review_key("verification_evidence"), height=120,
            )
            st.caption("Only choose “Save as verified” when you have personally validated the recorded cause against actual supporting evidence.")
        with c:
            for key, label in ACTION_FIELDS:
                edited[key] = st.text_area(
                    label, value=data[key], key=review_key(key), height=120,
                )
                owner_col, date_col = st.columns(2)
                assignment = data["assignments"][key]
                with owner_col:
                    owner = st.text_input(
                        f"{label} — responsible person / department", value=assignment["owner"],
                        key=review_key(key + "_owner"),
                    )
                with date_col:
                    target = st.text_input(
                        f"{label} — target date", value=assignment["target"],
                        key=review_key(key + "_target"), placeholder="e.g. 15-Jan-2027",
                    )
                edited["assignments"][key] = {"owner": owner, "target": target}
        pending_col, verified_col = st.columns(2)
        with pending_col:
            saved_pending = st.form_submit_button("Save review (verification pending)", type="primary")
        with verified_col:
            saved_verified = st.form_submit_button("Save as investigator-verified")

    if saved_pending or saved_verified:
        try:
            reviewed = review_result(edited, meta["severity"], confirm=saved_verified)
            save_case(reviewed, meta)
            case = st.session_state["rca_case"]
            data = case["data"]
            st.success("Review saved. Fishbone, Word report and action tracker are synchronized.")
        except ValueError as exc:
            st.error(str(exc))
        except Exception:
            st.error("Could not refresh the report. The last saved version is unchanged.")

    st.subheader("3. Saved investigation and export")
    if data["root_status"] == ROOT_VERIFIED:
        st.success("Root cause marked verified by the investigator. QMS approval is still pending.")
    else:
        st.info("Root cause remains a hypothesis. Record the supporting evidence and confirm it in the review form.")
    incomplete = missing_sections(data)
    if incomplete:
        st.warning("Draft sections still to complete: " + ", ".join(incomplete))
    st.caption("Downloads use the last saved review. Case data is session-only; download copies before leaving.")

    d1, d2, d3 = st.columns([1.4, 1, 1])
    with d1:
        st.download_button(
            "CAPA report (.docx)", data=case["word"],
            file_name=f"EdgeGuard_{case_id}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document", **DL_W,
        )
    with d2:
        st.download_button(
            "Fishbone (.png)", data=case["png"],
            file_name=f"EdgeGuard_{case_id}_fishbone.png", mime="image/png", **DL_W,
        )
    with d3:
        st.download_button(
            "Action tracker (.csv)", data=action_tracker_csv(data, meta),
            file_name=f"EdgeGuard_{case_id}_actions.csv", mime="text/csv", **DL_W,
        )
    tab1, tab2, tab3 = st.tabs(["Saved 6M fishbone", "Saved 5 Whys & evidence", "Saved CAPA plan"])
    with tab1:
        st.image(case["png"])
        st.caption("The diagram summarizes up to three causes per 6M category. All saved causes are in the register below and Word report.")
        with st.expander("Full cause register"):
            cards = "".join(panel_html(SIX_M_LABELS[k], ul_html(data["fishbone"].get(k, []))) for k in SIX_M)
            st.markdown(f"<div class='grid3'>{cards}</div>", unsafe_allow_html=True)
    with tab2:
        st.markdown(panel_html("Immediate containment", ul_html(data["containment"])), unsafe_allow_html=True)
        st.markdown(panel_html("Proposed 5-Whys investigation", chain_html(data["five_whys"])), unsafe_allow_html=True)
        st.markdown(panel_html("Suspected root cause", f"<p>{text_html(data['suspected_root_cause'] or 'Not entered')}</p>"), unsafe_allow_html=True)
        st.markdown(panel_html("Evidence to check", ul_html(data["evidence_to_check"])), unsafe_allow_html=True)
        st.markdown(panel_html("Investigator's record",
            kv_html("Status", data["root_status"])
            + f"<p>{text_html(data['verified_root_cause'] or 'No verified cause entered')}</p>"
            + f"<p>{text_html(data['verification_evidence'] or 'No supporting evidence entered')}</p>"), unsafe_allow_html=True)
    with tab3:
        for key, label in ACTION_FIELDS:
            assignment = data["assignments"][key]
            st.markdown(panel_html(label,
                        f"<p>{text_html(data[key] or 'Not entered')}</p>"
                        + kv_html("Owner", assignment["owner"] or "Not assigned")
                        + kv_html("Target", assignment["target"] or "Not scheduled")), unsafe_allow_html=True)

st.caption(
    "EdgeGuard AI is a decision-support tool. The investigation team must verify AI-suggested causes "
    "and approve actions using actual plant evidence."
)
