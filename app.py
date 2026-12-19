import io
import json
from datetime import datetime

import streamlit as st
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from groq import Groq
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT

st.set_page_config(
    page_title="EdgeGuard AI | RCA & CAPA Copilot",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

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

# ---------- THEMES: solid, high-contrast, leaf-green accents, NO fades ----------
THEMES = {
    "Light": {
        "app_bg": "#eef4ec",          # soft leaf-tinted off-white
        "panel": "#ffffff",           # pure white cards
        "panel_alt": "#dfeedd",       # sidebar / tab strip (solid leaf tint)
        "text": "#0d1b0f",            # near-black green
        "muted": "#2f4a33",           # dark leaf-gray (AA on white & panel_alt)
        "border": "#9fbf9c",          # solid leaf border
        "accent": "#2e7d32",          # leaf green primary
        "accent_dark": "#1b5e20",     # leaf green deep
        "accent_text": "#ffffff",     # text on green
        "hero_bg": "#0d3b1a",         # solid deep leaf (no gradient)
        "hero_text": "#ffffff",
        "hero_sub": "#d9f2dc",
        "input": "#ffffff",
        "tab_bg": "#cfe4cc",
        "tab_text": "#0d1b0f",
        "metric_bg": "#ffffff",
        "metric_label": "#2f4a33",
        "metric_value": "#1b5e20",
        "btn": "#2e7d32",
        "btn_hover": "#1b5e20",
        "download": "#1b5e20",
    },
    "Dark": {
        "app_bg": "#08110a",          # near-black green
        "panel": "#122016",           # dark leaf card
        "panel_alt": "#0f1c13",       # sidebar / tab strip
        "text": "#f1f8f0",            # near-white
        "muted": "#c4dcc4",           # light leaf-gray (AA on dark)
        "border": "#2f6b3a",          # leaf border
        "accent": "#66bb6a",          # bright leaf green
        "accent_dark": "#43a047",
        "accent_text": "#08110a",     # dark text on bright green
        "hero_bg": "#0d3b1a",         # solid deep leaf
        "hero_text": "#ffffff",
        "hero_sub": "#d9f2dc",
        "input": "#122016",
        "tab_bg": "#1a2e1f",
        "tab_text": "#f1f8f0",
        "metric_bg": "#122016",
        "metric_label": "#c4dcc4",
        "metric_value": "#66bb6a",
        "btn": "#43a047",
        "btn_hover": "#66bb6a",
        "download": "#2e7d32",
    },
}

with st.sidebar:
    st.markdown("## ⚙️ EdgeGuard AI")
    st.caption("Precision blade manufacturing | Root Cause Analysis | CAPA")
    theme_mode = st.radio("Display theme", ["Light", "Dark"], horizontal=True, index=0)
    api_key = st.secrets.get("GROQ_API_KEY", "") if "GROQ_API_KEY" in st.secrets else ""
    if not api_key:
        api_key = st.text_input("Groq API Key", type="password", placeholder="Paste your gsk_ key")

    st.divider()
    stage = st.selectbox("🏭 Blade manufacturing process", PROCESS_STAGES, index=9)
    problem_type = st.selectbox("🔎 Problem / defect category", PROBLEM_TYPES, index=0)
    severity = st.selectbox(
        "🚦 Severity", ["Critical (Line Stop)", "Major (Batch Quarantine)", "Minor (Process Drift)"], index=1
    )
    st.caption("Select the process where the defect was detected. If the defect relates to another operation, choose Other / Support Process.")
    st.divider()
    if st.button("⚡ Load sample blade defect", use_container_width=True):
        st.session_state["sample_defect"] = (
            "Micro-chipping (5–12 microns) detected on the cutting edge after finish grinding "
            "on Line 2, causing 3.2% batch rejection and high initial cutting force (>45 g)."
        )

# ---------- GLOBAL CSS: solid colors, no gradients, no opacity/fades ----------
T = THEMES[theme_mode]
st.markdown(
f"""
<style>
:root {{ color-scheme: {'light' if theme_mode == 'Light' else 'dark'}; }}

/* App + base surfaces */
.stApp {{ background: {T['app_bg']} !important; color: {T['text']} !important;
         font-family: 'Segoe UI', Arial, sans-serif; }}
[data-testid="stAppViewContainer"], [data-testid="stHeader"] {{ background: {T['app_bg']} !important; }}
[data-testid="stSidebar"] {{ background: {T['panel_alt']} !important;
         border-right: 1px solid {T['border']} !important; }}

/* Scoped text color — never blanket-span */
.stApp [data-testid="stMarkdownContainer"],
.stApp [data-testid="stMarkdownContainer"] p,
.stApp [data-testid="stMarkdownContainer"] li,
.stApp [data-testid="stMarkdownContainer"] span,
.stApp [data-testid="stMarkdownContainer"] strong,
.stApp label {{ color: {T['text']} !important; }}

.stCaption, [data-testid="stCaptionContainer"] {{ color: {T['muted']} !important; }}

/* Inputs */
[data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
[data-baseweb="select"] > div {{
 background: {T['input']} !important; color: {T['text']} !important;
 border: 1px solid {T['border']} !important; border-radius: 9px !important;
}}
[data-baseweb="popover"], [data-baseweb="menu"] {{ background: {T['panel']} !important; }}
[data-baseweb="option"] {{ color: {T['text']} !important; }}
[data-baseweb="option"]:hover {{ background: {T['panel_alt']} !important; }}

/* Radio */
[data-testid="stRadio"] label, [data-testid="stRadio"] span {{ color: {T['text']} !important; }}

/* Hero — SOLID deep leaf, no gradient */
.hero {{ background: {T['hero_bg']} !important;
 border: 1px solid {T['border']}; border-left: 8px solid {T['accent']};
 border-radius: 16px; padding: 24px 28px; margin: 4px 0 22px 0; }}
.hero h1 {{ color: {T['hero_text']} !important; font-size: 2rem; margin: 0; font-weight: 800; }}
.hero p {{ color: {T['hero_sub']} !important; margin: 7px 0 0 0; font-size: 1rem; }}

/* Panels — solid white / dark leaf card */
.panel {{ background: {T['panel']} !important;
 border: 1px solid {T['border']}; border-radius: 13px;
 padding: 18px 20px; margin: 10px 0; }}
.panel h3 {{ color: {T['text']} !important; margin-top: 0; }}
.panel p, .panel li {{ color: {T['text']} !important; }}

/* Buttons — solid green, no gradient */
div.stButton > button {{
 background: {T['btn']} !important; color: {T['accent_text']} !important;
 border: 1px solid {T['accent_dark']} !important; border-radius: 10px;
 font-weight: 750; padding: .65rem 1rem; }}
div.stButton > button:hover {{ background: {T['btn_hover']} !important; color: {T['accent_text']} !important; }}
div.stDownloadButton > button {{
 background: {T['download']} !important; color: #ffffff !important;
 border: 1px solid {T['accent_dark']} !important; border-radius: 10px; font-weight: 750; }}
div.stDownloadButton > button:hover {{ background: {T['accent_dark']} !important; color: #ffffff !important; }}

/* Tabs — solid strip, solid selected */
.stTabs [data-baseweb="tab-list"] {{ gap: 8px; background: {T['tab_bg']} !important;
 padding: 7px; border-radius: 11px; }}
.stTabs [data-baseweb="tab"] {{ color: {T['tab_text']} !important; border-radius: 8px; font-weight: 650;
 background: transparent !important; }}
.stTabs [aria-selected="true"] {{ background: {T['accent']} !important; color: {T['accent_text']} !important; }}

/* Metrics */
[data-testid="stMetric"] {{ background: {T['metric_bg']} !important;
 border: 1px solid {T['border']} !important; padding: 12px; border-radius: 10px; }}
[data-testid="stMetricLabel"] {{ color: {T['metric_label']} !important; }}
[data-testid="stMetricValue"] {{ color: {T['metric_value']} !important; }}

/* Expander */
[data-testid="stExpander"] {{ background: {T['panel']} !important; border: 1px solid {T['border']} !important;
 border-radius: 10px; }}
[data-testid="stExpander"] summary {{ color: {T['text']} !important; }}

/* Alerts (error/warning/info) — keep readable */
[data-testid="stAlert"] {{ color: {T['text']} !important; }}
</style>

<div class="hero">
<h1>⚙️ EdgeGuard AI — Root Cause & CAPA Copilot</h1>
<p>Razor blade manufacturing • 6M Fishbone • 5-Whys • ISO 9001 CAPA • Editable Word report</p>
</div>
""", unsafe_allow_html=True)


# ----------------------- Diagram image for preview / optional PNG -----------------------
def draw_a4_fishbone(defect_title, stage, fishbone_data):
    fig, ax = plt.subplots(figsize=(11.69, 8.27), dpi=250)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 70)
    ax.axis("off")
    ax.add_patch(patches.Rectangle((1.5, 1.5), 97, 67, linewidth=1.5, edgecolor="#1e293b", facecolor="none"))
    ax.add_patch(patches.Rectangle((1.5, 62.5), 97, 6, linewidth=1, edgecolor="#1e293b", facecolor="#0d3b1a"))
    ax.text(3.5, 65.5, "ISHIKAWA (6M) ROOT CAUSE FISHBONE", color="white", fontsize=12, weight="bold", va="center")
    ax.text(96.5, 65.5, f"{stage} | {datetime.now():%Y-%m-%d}", color="#d9f2dc", fontsize=8, ha="right", va="center")
    y = 33.5
    ax.annotate("", xy=(77, y), xytext=(6, y), arrowprops=dict(arrowstyle="->", lw=3, color="#0d3b1a"))
    head = patches.FancyBboxPatch((77.5, 25.5), 19, 16, boxstyle="round,pad=.5", linewidth=2, edgecolor="#b91c1c", facecolor="#fff1f2")
    ax.add_patch(head)
    ax.text(87, 39, "EFFECT / DEFECT", color="#b91c1c", fontsize=8, weight="bold", ha="center")
    words, lines, curr = defect_title.split(), [], ""
    for word in words:
        if len(curr + " " + word) <= 23:
            curr = (curr + " " + word).strip()
        else:
            lines.append(curr); curr = word
    if curr: lines.append(curr)
    ax.text(87, 32, "\n".join(lines[:5]), color="#0d1b0f", fontsize=8.5, weight="bold", ha="center", va="center")
    categories = [
        ("Man", "Man (Operator)", 24, 56, 15, True),
        ("Machine", "Machine (Equipment)", 47, 56, 38, True),
        ("Material", "Material (Steel / Coating)", 70, 56, 61, True),
        ("Method", "Method (Process / SOP)", 24, 11, 15, False),
        ("Measurement", "Measurement (QC / Gauges)", 47, 11, 38, False),
        ("Mother Nature", "Environment", 70, 11, 61, False),
    ]
    for key, label, xt, yt, xs, top in categories:
        ax.plot([xt, xs], [yt, y], color="#2e7d32", lw=2)
        py = yt + (0.8 if top else -3.8)
        ax.add_patch(patches.FancyBboxPatch((xt-9.5, py), 19, 3.2, boxstyle="round,pad=.25", edgecolor="#1b5e20", facecolor="#d9f2dc"))
        ax.text(xt, py+1.6, label, color="#0d3b1a", fontsize=7.3, weight="bold", ha="center", va="center")
        causes = fishbone_data.get(key, [])
        for idx, cause in enumerate(causes[:3]):
            frac = [0.30, 0.62, 0.88][idx]
            rx, ry = xt + frac*(xs-xt), yt + frac*(y-yt)
            ax.plot([rx-13.5, rx], [ry, ry], color="#4a6b4e", lw=1)
            txt = str(cause)
            if len(txt) > 34: txt = txt[:31] + "..."
            ax.text(rx-.4, ry+.35 if top else ry-.35, "• " + txt, color="#1a2e1f", fontsize=6.5,
                    ha="right", va="bottom" if top else "top")
    ax.text(3.5, 3, "EdgeGuard AI | 6M cause categories | Review and validate causes with process owners",
            color="#4a6b4e", fontsize=7)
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
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)

def set_cell_text(cell, text, bold=False, color="0d1b0f", size=9):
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
    image_paragraph = doc.add_paragraph()
    image_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    image_paragraph.paragraph_format.space_before = Pt(0)
    image_paragraph.paragraph_format.space_after = Pt(0)
    image_paragraph.add_run().add_picture(io.BytesIO(fishbone_png), width=Inches(10.35))

    doc.add_page_break()
    reg_heading = doc.add_paragraph()
    reg_heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    reg_run = reg_heading.add_run("EDITABLE 6M CAUSE REGISTER")
    reg_run.bold = True
    reg_run.font.size = Pt(14)
    reg_run.font.color.rgb = RGBColor(13, 59, 26)

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    mr = meta.add_run(f"Process: {stage}    |    Problem: {defect_desc}    |    Date: {datetime.now():%d-%b-%Y}")
    mr.font.size = Pt(8)
    mr.font.color.rgb = RGBColor(46, 125, 50)

    labels = [
        ("Man (Operator)", "Man"),
        ("Machine (Equipment)", "Machine"),
        ("Material (Steel / Coating)", "Material"),
        ("Method (Process / SOP)", "Method"),
        ("Measurement (QC / Gauges)", "Measurement"),
        ("Environment", "Mother Nature"),
    ]
    table = doc.add_table(rows=1, cols=2)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_cell_text(table.cell(0, 0), "6M Category", True, "FFFFFF", 9)
    set_cell_text(table.cell(0, 1), "Possible Causes / Investigation Points (editable)", True, "FFFFFF", 9)
    shade_cell(table.cell(0, 0), "1b5e20")
    shade_cell(table.cell(0, 1), "1b5e20")

    for label, key in labels:
        cells = table.add_row().cells
        set_cell_text(cells[0], label, True, "0d3b1a", 9)
        shade_cell(cells[0], "d9f2dc")
        causes = fishbone.get(key, []) or ["Add investigation cause here"]
        set_cell_text(cells[1], "\n".join(f"• {cause}" for cause in causes), False, "1a2e1f", 9)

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
        run.font.color.rgb = RGBColor(74, 107, 78)


def build_a4_word_report(data, stage, defect_desc, problem_type, fishbone_png):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
    sec.top_margin = Inches(.55); sec.bottom_margin = Inches(.55)
    sec.left_margin = Inches(.6); sec.right_margin = Inches(.6)

    title = doc.add_paragraph(); title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = title.add_run("CORRECTIVE & PREVENTIVE ACTION (CAPA) REPORT")
    tr.bold = True; tr.font.size = Pt(16); tr.font.color.rgb = RGBColor(13, 59, 26)
    sub = doc.add_paragraph(); sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sr = sub.add_run("ISO 9001:2015 | Razor Blade Manufacturing | EdgeGuard AI")
    sr.font.size = Pt(9); sr.font.color.rgb = RGBColor(46, 125, 50)

    meta = doc.add_table(rows=4, cols=4); meta.style = "Table Grid"
    rows = [
        ("Document ID", f"CAPA-{datetime.now():%Y%m%d-%H%M}", "Date", f"{datetime.now():%d-%b-%Y}"),
        ("Process Stage", stage, "Problem Type", problem_type),
        ("Severity", data.get("severity", "Major"), "Department", "QC / QA & QMS"),
        ("Status", "Open – Investigation / containment", "Prepared by", "________________"),
    ]
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            set_cell_text(meta.cell(ri, ci), val, bold=(ci in (0, 2)), size=8)
            if ci in (0, 2): shade_cell(meta.cell(ri, ci), "d9f2dc")

    def section(text):
        p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(3)
        r = p.add_run(text); r.bold = True; r.font.size = Pt(11); r.font.color.rgb = RGBColor(27, 94, 32)

    section("1. NON-CONFORMANCE / DEFECT DESCRIPTION")
    p = doc.add_paragraph(defect_desc); p.paragraph_format.space_after = Pt(3)
    for r in p.runs: r.font.size = Pt(9)

    section("2. IMMEDIATE CONTAINMENT ACTION (0–24 HOURS)")
    for item in data.get("containment", []):
        p = doc.add_paragraph(str(item), style="List Bullet")
        for r in p.runs: r.font.size = Pt(9)

    section("3. 5-WHYS ROOT CAUSE DRILL-DOWN")
    wt = doc.add_table(rows=1, cols=2); wt.style = "Table Grid"
    set_cell_text(wt.cell(0, 0), "Step", True, "FFFFFF", 9)
    set_cell_text(wt.cell(0, 1), "Investigation Finding", True, "FFFFFF", 9)
    shade_cell(wt.cell(0, 0), "1b5e20"); shade_cell(wt.cell(0, 1), "1b5e20")
    for i, finding in enumerate(data.get("five_whys", []), 1):
        cells = wt.add_row().cells
        set_cell_text(cells[0], f"Why #{i}", True, size=8)
        set_cell_text(cells[1], finding, size=8)

    section("4. CORRECTIVE & PREVENTIVE ACTION PLAN")
    ct = doc.add_table(rows=1, cols=3); ct.style = "Table Grid"
    for i, h in enumerate(["Action Type", "Action Description", "Owner / Target"]):
        set_cell_text(ct.cell(0, i), h, True, "FFFFFF", 8)
        shade_cell(ct.cell(0, i), "1b5e20")
    action_rows = [
        ("Corrective Action", data.get("corrective_action", ""), "Process & QC Engineer / 48 hours"),
        ("Preventive Action", data.get("preventive_action", ""), "QMS & Production / 7 days"),
        ("Effectiveness Verification", data.get("verification", ""), "QC / QA / 30 days"),
    ]
    for vals in action_rows:
        cells = ct.add_row().cells
        for i, val in enumerate(vals): set_cell_text(cells[i], val, bold=(i == 0), size=8)

    section("5. QMS APPROVAL & SIGN-OFF")
    stbl = doc.add_table(rows=2, cols=3); stbl.style = "Table Grid"
    for i, role in enumerate(["Prepared By (QC)", "Reviewed By (Production)", "Approved By (QMS)"]):
        set_cell_text(stbl.cell(0, i), role, True, size=8)
        set_cell_text(stbl.cell(1, i), "Signature / Date: __________________", size=8)

    sec2 = doc.add_section()
    sec2.orientation = WD_ORIENT.LANDSCAPE
    sec2.page_width, sec2.page_height = Inches(11.69), Inches(8.27)
    sec2.top_margin = Inches(.4); sec2.bottom_margin = Inches(.4)
    sec2.left_margin = Inches(.45); sec2.right_margin = Inches(.45)
    add_fishbone_page(doc, defect_desc, stage, data.get("fishbone", {}), fishbone_png)

    out = io.BytesIO(); doc.save(out); out.seek(0)
    return out.getvalue()


# ----------------------- Main form -----------------------
default_text = st.session_state.get("sample_defect", "")
left, right = st.columns([1.45, 1])
with left:
    defect_input = st.text_area(
        "📝 Describe the non-conformance / shop-floor defect",
        value=default_text,
        height=130,
        placeholder="Example: Uneven PTFE coating thickness on Batch B-109 is causing high initial cutting force (>45 g)...",
    )
with right:
    st.markdown(
        f"<div class='panel'><h3>Selected investigation scope</h3>"
        f"<p><b>Process:</b> {stage}</p>"
        f"<p><b>Problem type:</b> {problem_type}</p>"
        f"<p><b>Severity:</b> {severity}</p>"
        f"<p style='color:{T['muted']}'>AI-generated causes are hypotheses. "
        f"Confirm them with process data, inspection and team investigation.</p></div>",
        unsafe_allow_html=True,
    )

generate_clicked = st.button("🚀 Generate Root Cause Analysis & CAPA Report", use_container_width=True)

if generate_clicked:
    if not api_key:
        st.error("Please add your GROQ_API_KEY in Streamlit Secrets or enter it in the sidebar.")
    elif not defect_input.strip():
        st.warning("Please enter a defect description first.")
    else:
        with st.spinner("Investigating the selected blade process and preparing the RCA / CAPA report..."):
            try:
                client = Groq(api_key=api_key)
                system_prompt = """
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
                user_msg = (
                    f"Manufacturing stage: {stage}\nProblem type: {problem_type}\nSeverity: {severity}\n"
                    f"Defect description: {defect_input}\n"
                    "Prepare a practical, evidence-based investigation suitable for an ISO 9001 CAPA record."
                )
                response = client.chat.completions.create(
                    model="openai/gpt-oss-120b",
                    messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_msg}],
                    temperature=0.2,
                    response_format={"type": "json_object"},
                )
                parsed = json.loads(response.choices[0].message.content)
                parsed["severity"] = severity
                for key in ["Man", "Machine", "Material", "Method", "Measurement", "Mother Nature"]:
                    parsed.setdefault("fishbone", {}).setdefault(key, [])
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
    st.subheader("📊 Analysis results")
    m1, m2, m3 = st.columns(3)
    m1.metric("Process stage", meta.get("stage", "—"))
    m2.metric("Problem category", meta.get("problem_type", "—"))
    m3.metric("Severity", data.get("severity", "—"))
    d1, d2 = st.columns([1.5, 1])
    with d1:
        st.download_button(
            "📄 Download CAPA Report — Matching Fishbone + Editable Causes (.docx)",
            data=st.session_state["word_bytes"],
            file_name=f"EdgeGuard_CAPA_{datetime.now():%Y%m%d_%H%M}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=True,
        )
    with d2:
        st.download_button(
            "🖼️ Download Fishbone Preview (PNG)",
            data=st.session_state["fishbone_png"],
            file_name=f"EdgeGuard_Fishbone_{datetime.now():%Y%m%d}.png",
            mime="image/png",
            use_container_width=True,
        )

    tab1, tab2, tab3 = st.tabs(["🐟 6M Fishbone", "🔍 Containment & 5-Whys", "📋 Corrective & Preventive Actions"])
    with tab1:
        st.markdown(
            "<div class='panel'><h3>6M Ishikawa diagram preview</h3>"
            "<p>The Word report uses this same fishbone graphic. Its individual causes are also provided "
            "in an editable Word cause register on the following page.</p></div>",
            unsafe_allow_html=True,
        )
        st.image(st.session_state["fishbone_png"], use_container_width=True)
        with st.expander("Review fishbone causes"):
            for category, causes in data.get("fishbone", {}).items():
                st.markdown(f"**{category}**")
                for cause in causes: st.write(f"• {cause}")
    with tab2:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("<div class='panel'><h3>🚨 Immediate containment</h3>", unsafe_allow_html=True)
            for item in data.get("containment", []): st.markdown(f"- {item}")
            st.markdown("</div>", unsafe_allow_html=True)
        with c2:
            st.markdown("<div class='panel'><h3>🧠 5-Whys investigation</h3>", unsafe_allow_html=True)
            for i, why in enumerate(data.get("five_whys", []), 1): st.markdown(f"**Why {i}:** {why}")
            st.markdown("</div>", unsafe_allow_html=True)
    with tab3:
        st.markdown("<div class='panel'><h3>✅ Corrective action</h3>", unsafe_allow_html=True)
        st.write(data.get("corrective_action", "")); st.markdown("</div>", unsafe_allow_html=True)
        st.markdown("<div class='panel'><h3>🛡️ Preventive action</h3>", unsafe_allow_html=True)
        st.write(data.get("preventive_action", "")); st.markdown("</div>", unsafe_allow_html=True)
        st.markdown("<div class='panel'><h3>📈 Effectiveness verification</h3>", unsafe_allow_html=True)
        st.write(data.get("verification", "")); st.markdown("</div>", unsafe_allow_html=True)

st.caption("EdgeGuard AI is a decision-support tool. The investigation team must verify AI-suggested causes and approve actions using actual plant evidence.")
