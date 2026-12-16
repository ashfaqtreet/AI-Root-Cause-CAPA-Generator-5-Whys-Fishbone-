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

# ==========================================
# 1. PAGE CONFIG & STYLISH 3D INDUSTRIAL CSS
# ==========================================
st.set_page_config(
    page_title="EdgeGuard AI | Precision QC & CAPA Copilot",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    /* Main Background & Typography */
    .stApp {
        background: linear-gradient(135deg, #0b1120 0%, #0f172a 50%, #1e293b 100%);
        color: #f8fafc;
        font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    }

    /* Sidebar Styling */
    [data-testid="stSidebar"] {
        background-color: #090d16;
        border-right: 1px solid #334155;
    }

    /* Stylish Hero Header Banner */
    .hero-banner {
        background: linear-gradient(90deg, #1e293b 0%, #0f172a 100%);
        border-left: 6px solid #0ea5e9;
        border-radius: 12px;
        padding: 20px 28px;
        margin-bottom: 24px;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.45);
    }
    .hero-title {
        font-size: 2.1rem;
        font-weight: 800;
        color: #ffffff;
        margin: 0;
        letter-spacing: 0.5px;
    }
    .hero-sub {
        font-size: 1.05rem;
        color: #38bdf8;
        margin-top: 4px;
        font-weight: 500;
    }

    /* 3D Tactile Buttons (Primary Action) */
    div.stButton > button {
        background: linear-gradient(180deg, #0ea5e9 0%, #0284c7 100%);
        color: #ffffff !important;
        font-weight: 700 !important;
        font-size: 1rem !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 0.65rem 1.4rem !important;
        box-shadow: 0 6px 0 #0369a1, 0 10px 18px rgba(0, 0, 0, 0.45) !important;
        transition: all 0.12s ease-in-out !important;
        text-transform: uppercase;
        letter-spacing: 0.6px;
    }
    div.stButton > button:hover {
        background: linear-gradient(180deg, #38bdf8 0%, #0ea5e9 100%);
        transform: translateY(-2px);
        box-shadow: 0 8px 0 #0369a1, 0 14px 22px rgba(14, 165, 233, 0.35) !important;
    }
    div.stButton > button:active {
        transform: translateY(4px) !important;
        box-shadow: 0 2px 0 #0369a1, 0 4px 8px rgba(0, 0, 0, 0.4) !important;
    }

    /* Green 3D Accent for Download Buttons */
    div.stDownloadButton > button {
        background: linear-gradient(180deg, #22c55e 0%, #16a34a 100%) !important;
        color: #ffffff !important;
        font-weight: 700 !important;
        font-size: 1rem !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 0.65rem 1.4rem !important;
        box-shadow: 0 6px 0 #15803d, 0 10px 18px rgba(0, 0, 0, 0.45) !important;
        transition: all 0.12s ease-in-out !important;
        text-transform: uppercase;
        letter-spacing: 0.6px;
    }
    div.stDownloadButton > button:hover {
        background: linear-gradient(180deg, #4ade80 0%, #22c55e 100%) !important;
        transform: translateY(-2px);
        box-shadow: 0 8px 0 #15803d, 0 14px 22px rgba(34, 197, 94, 0.35) !important;
    }
    div.stDownloadButton > button:active {
        transform: translateY(4px) !important;
        box-shadow: 0 2px 0 #15803d, 0 4px 8px rgba(0, 0, 0, 0.4) !important;
    }

    /* Styled Information Cards */
    .qms-card {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-top: 4px solid #0ea5e9;
        border-radius: 10px;
        padding: 18px 22px;
        margin-bottom: 16px;
        box-shadow: 0 6px 16px rgba(0, 0, 0, 0.3);
    }
    .qms-card-warn {
        border-top: 4px solid #f97316;
    }
    .qms-card-green {
        border-top: 4px solid #22c55e;
    }
    .card-heading {
        font-size: 1.15rem;
        font-weight: 700;
        color: #f8fafc;
        margin-bottom: 10px;
    }

    /* Stylish Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        background-color: #0f172a;
        padding: 8px;
        border-radius: 12px;
        border: 1px solid #334155;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #1e293b;
        border-radius: 8px;
        color: #cbd5e1;
        font-weight: 600;
        padding: 10px 20px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #0ea5e9 !important;
        color: #ffffff !important;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. A4 LANDSCAPE FISHBONE GENERATOR (300 DPI)
# ==========================================
def draw_a4_fishbone(defect_title, stage, fishbone_data):
    """
    Draws a high-resolution, print-ready A4 Landscape (11.69 x 8.27 in)
    Ishikawa (6M) Fishbone Diagram and returns PNG bytes.
    """
    fig, ax = plt.subplots(figsize=(11.69, 8.27), dpi=300)
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#ffffff")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 70)
    ax.axis("off")

    # Outer Engineering Border
    border = patches.Rectangle((1.5, 1.5), 97, 67, linewidth=1.8, edgecolor="#1e293b", facecolor="none")
    ax.add_patch(border)

    # Header Block (ISO Title Block Style)
    header_box = patches.Rectangle((1.5, 62.5), 97, 6, linewidth=1.2, edgecolor="#1e293b", facecolor="#0f172a")
    ax.add_patch(header_box)
    ax.text(3.5, 65.5, "ISHIKAWA (6M) ROOT CAUSE FISHBONE DIAGRAM", color="#ffffff", fontsize=13, fontweight="bold", va="center")
    ax.text(96.5, 65.5, f"Stage: {stage}  |  Date: {datetime.now().strftime('%Y-%m-%d')}", color="#38bdf8", fontsize=9.5, fontweight="bold", ha="right", va="center")

    # Main Central Spine
    spine_y = 33.5
    ax.annotate("", xy=(77, spine_y), xytext=(6, spine_y),
                arrowprops=dict(arrowstyle="->", lw=3.2, color="#0f172a"))

    # Fish Head (Effect / Defect Box)
    head_box = patches.FancyBboxPatch((77.5, 25.5), 19, 16,
                                      boxstyle="round,pad=0.6,rounding_size=1.5",
                                      linewidth=2, edgecolor="#b91c1c", facecolor="#fef2f2")
    ax.add_patch(head_box)
    ax.text(87, 39.2, "EFFECT / DEFECT", color="#b91c1c", fontsize=9, fontweight="bold", ha="center")

    # Wrap defect title cleanly
    words = defect_title.split()
    lines, curr = [], ""
    for w in words:
        if len(curr + " " + w) <= 22:
            curr = (curr + " " + w).strip()
        else:
            lines.append(curr)
            curr = w
    if curr:
        lines.append(curr)
    wrapped_defect = "\n".join(lines[:5])
    ax.text(87, 32.2, wrapped_defect, color="#0f172a", fontsize=9.5, fontweight="bold", ha="center", va="center")

    # 6M Categories Layout (3 Top Ribs, 3 Bottom Ribs)
    top_cats = [("Man (Operator)", 24, 56, 15, 33.5),
                ("Machine (Equipment)", 47, 56, 38, 33.5),
                ("Material (Steel/Coating)", 70, 56, 61, 33.5)]

    bot_cats = [("Method (Process/SOP)", 24, 11, 15, 33.5),
                ("Measurement (QC/Gauges)", 47, 11, 38, 33.5),
                ("Mother Nature (Environment)", 70, 11, 61, 33.5)]

    def plot_rib(cat_key, x_top, y_top, x_spine, y_spine, is_top=True):
        # Diagonal main rib
        ax.plot([x_top, x_spine], [y_top, y_spine], color="#0284c7", linewidth=2.2)

        # Category Header Pill
        pill_y = y_top + (0.8 if is_top else -3.8)
        cat_box = patches.FancyBboxPatch((x_top - 9.5, pill_y), 19, 3.2,
                                         boxstyle="round,pad=0.3,rounding_size=0.8",
                                         linewidth=1.5, edgecolor="#0369a1", facecolor="#e0f2fe")
        ax.add_patch(cat_box)
        ax.text(x_top, pill_y + 1.6, cat_key, color="#0c4a6e", fontsize=8.8, fontweight="bold", ha="center", va="center")

        # Match dictionary key loosely
        causes = []
        for k, v in fishbone_data.items():
            if cat_key.split()[0].lower() in k.lower():
                causes = v
                break

        offsets = [0.30, 0.62, 0.88]
        for idx, cause in enumerate(causes[:3]):
            t = offsets[idx]
            rx = x_top + t * (x_spine - x_top)
            ry = y_top + t * (y_spine - y_top)
            # Horizontal sub-branch to the left
            ax.plot([rx - 13.5, rx], [ry, ry], color="#475569", linewidth=1.2)
            short_cause = (cause[:34] + "...") if len(cause) > 37 else cause
            ax.text(rx - 0.5, ry + 0.5, f"• {short_cause}", color="#1e293b", fontsize=7.6, ha="right", va="bottom")

    for c_name, xt, yt, xs, ys in top_cats:
        plot_rib(c_name, xt, yt, xs, ys, is_top=True)

    for c_name, xt, yt, xs, ys in bot_cats:
        plot_rib(c_name, xt, yt, xs, ys, is_top=False)

    # Footer Note
    ax.text(3.5, 3.0, "Generated by EdgeGuard AI  |  ISO 9001:2015 Quality Management System Standard Format (A4 Landscape)",
            color="#64748b", fontsize=8, va="center")

    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=300, bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()

# ==========================================
# 3. A4 WORD DOCUMENT (.DOCX) REPORT BUILDER
# ==========================================
def build_a4_word_report(data, stage, defect_desc, fishbone_png_bytes):
    doc = Document()

    # Configure Page 1 as A4 Portrait
    sec1 = doc.sections[0]
    sec1.page_width = Inches(8.27)
    sec1.page_height = Inches(11.69)
    sec1.top_margin = Inches(0.6)
    sec1.bottom_margin = Inches(0.6)
    sec1.left_margin = Inches(0.65)
    sec1.right_margin = Inches(0.65)

    # Document Header Title
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_t = title.add_run("CORRECTIVE & PREVENTIVE ACTION (CAPA) REPORT")
    run_t.bold = True
    run_t.font.size = Pt(16)
    run_t.font.color.rgb = RGBColor(15, 23, 42)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_s = sub.add_run("ISO 9001:2015 Quality Management System  |  Precision Engineering Division")
    run_s.font.size = Pt(10)
    run_s.font.color.rgb = RGBColor(2, 132, 199)

    # Metadata Control Table
    meta_table = doc.add_table(rows=3, cols=4)
    meta_table.style = "Table Grid"
    meta_cells = [
        ("Document ID:", f"CAPA-{datetime.now().strftime('%Y%m%d-%H%M')}", "Date:", datetime.now().strftime("%d-%b-%Y")),
        ("Process Stage:", stage, "Department:", "QC / QA & QMS"),
        ("Severity Level:", data.get("severity", "High"), "Status:", "Open – Containment Active")
    ]
    for r_idx, row_vals in enumerate(meta_cells):
        for c_idx, val in enumerate(row_vals):
            cell = meta_table.cell(r_idx, c_idx)
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.font.size = Pt(9.5)
            if c_idx % 2 == 0:
                r.bold = True

    def add_section_heading(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(12)
        r.font.color.rgb = RGBColor(3, 105, 161)

    # 1. Problem Statement
    add_section_heading("1. NON-CONFORMANCE / DEFECT DESCRIPTION")
    p_def = doc.add_paragraph(defect_desc)
    p_def.runs[0].font.size = Pt(10)

    # 2. Immediate Containment
    add_section_heading("2. IMMEDIATE CONTAINMENT ACTION (0–24 HOURS)")
    for item in data.get("containment", []):
        bp = doc.add_paragraph(item, style="List Bullet")
        bp.runs[0].font.size = Pt(10)

    # 3. 5-Whys Table
    add_section_heading("3. 5-WHYS ROOT CAUSE DRILL-DOWN")
    why_table = doc.add_table(rows=1, cols=2)
    why_table.style = "Table Grid"
    hdr = why_table.rows[0].cells
    hdr[0].paragraphs[0].add_run("Step").bold = True
    hdr[1].paragraphs[0].add_run("Root Cause Investigation Finding").bold = True
    for idx, w_text in enumerate(data.get("five_whys", []), 1):
        row = why_table.add_row().cells
        row[0].paragraphs[0].add_run(f"Why #{idx}").bold = True
        row[1].paragraphs[0].add_run(w_text).font.size = Pt(9.5)

    # 4. CAPA Action Plan Table
    add_section_heading("4. CORRECTIVE & PREVENTIVE ACTION (CAPA) PLAN")
    capa_table = doc.add_table(rows=4, cols=3)
    capa_table.style = "Table Grid"
    c_hdr = capa_table.rows[0].cells
    c_hdr[0].paragraphs[0].add_run("Action Type").bold = True
    c_hdr[1].paragraphs[0].add_run("Action Description").bold = True
    c_hdr[2].paragraphs[0].add_run("Owner / Target").bold = True

    capa_rows = [
        ("Corrective Action", data.get("corrective_action", ""), "Process & QC Eng. (48 Hrs)"),
        ("Preventive Action", data.get("preventive_action", ""), "QMS & Production Mgr. (7 Days)"),
        ("Effectiveness Verification", data.get("verification", ""), "Lead Auditor / QC Mgr. (30 Days)")
    ]
    for idx, (atype, adesc, aown) in enumerate(capa_rows, 1):
        r = capa_table.rows[idx].cells
        r[0].paragraphs[0].add_run(atype).bold = True
        r[1].paragraphs[0].add_run(adesc).font.size = Pt(9.5)
        r[2].paragraphs[0].add_run(aown).font.size = Pt(9.5)

    # 5. Sign-off Block
    add_section_heading("5. QMS APPROVAL & SIGN-OFF")
    sign_table = doc.add_table(rows=2, cols=3)
    sign_table.style = "Table Grid"
    for idx, role in enumerate(["Prepared By (QC Engineer)", "Reviewed By (Production Mgr)", "Approved By (QMS Manager)"]):
        sign_table.cell(0, idx).paragraphs[0].add_run(role).bold = True
        sign_table.cell(1, idx).paragraphs[0].add_run("\nSignature & Date: _______________").font.size = Pt(9)

    # ==========================================
    # ADD A4 LANDSCAPE SECTION FOR FISHBONE
    # ==========================================
    sec2 = doc.add_section()
    sec2.orientation = WD_ORIENT.LANDSCAPE
    sec2.page_width = Inches(11.69)
    sec2.page_height = Inches(8.27)
    sec2.top_margin = Inches(0.35)
    sec2.bottom_margin = Inches(0.35)
    sec2.left_margin = Inches(0.4)
    sec2.right_margin = Inches(0.4)

    img_p = doc.add_paragraph()
    img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    img_run = img_p.add_run()
    img_run.add_picture(io.BytesIO(fishbone_png_bytes), width=Inches(10.8))

    out_buf = io.BytesIO()
    doc.save(out_buf)
    out_buf.seek(0)
    return out_buf.getvalue()

# ==========================================
# 4. SIDEBAR & SAMPLE PRESETS
# ==========================================
with st.sidebar:
    st.markdown("### ⚙️ EdgeGuard AI Controls")
    api_key = st.secrets.get("GROQ_API_KEY", "") if "GROQ_API_KEY" in st.secrets else ""
    if not api_key:
        api_key = st.text_input("Enter Groq API Key", type="password", placeholder="gsk_...")

    st.markdown("---")
    stage = st.selectbox(
        "🏭 Manufacturing Stage",
        [
            "Stamping & Perforation",
            "Heat Treatment & Hardening",
            "Rough & Finish Grinding / Honing",
            "Sputtering (Cr/Pt Coating)",
            "PTFE Polymer Coating & Sintering",
            "Final Optical QC & Packaging"
        ],
        index=2
    )

    severity = st.selectbox(
        "🚨 Defect Severity",
        ["Critical (Line Stop)", "Major (Batch Quarantine)", "Minor (Process Drift)"],
        index=1
    )

    st.markdown("---")
    if st.button("⚡ Load Sample Blade Defect", use_container_width=True):
        st.session_state["sample_defect"] = (
            "Micro-chipping (5–12 microns) detected on cutting edge after finish grinding "
            "on Line 2, causing 3.2% batch rejection and high initial cutting force (>45g)."
        )

# ==========================================
# 5. MAIN DASHBOARD UI
# ==========================================
st.markdown("""
<div class="hero-banner">
    <div class="hero-title">⚙️ EdgeGuard AI — Root Cause & CAPA Copilot</div>
    <div class="hero-sub">Precision Engineering & Razor Blade Manufacturing  |  5-Whys • A4 Fishbone • ISO 9001 Word Export</div>
</div>
""", unsafe_allow_html=True)

default_text = st.session_state.get("sample_defect", "")
defect_input = st.text_area(
    "📝 Describe the Non-Conformance / Shop-Floor Defect:",
    value=default_text,
    height=105,
    placeholder="Example: Uneven PTFE coating thickness causing high initial cutting force (>45g) on Batch B-109..."
)

col_btn1, _ = st.columns([1.4, 2.6])
with col_btn1:
    generate_clicked = st.button("🚀 Generate RCA & A4 CAPA", use_container_width=True)

# ==========================================
# 6. GROQ AI EXECUTION
# ==========================================
if generate_clicked:
    if not api_key:
        st.error("Please add your GROQ_API_KEY in Streamlit Secrets or enter it in the sidebar.")
    elif not defect_input.strip():
        st.warning("Please enter a defect description or click 'Load Sample Blade Defect' in the sidebar.")
    else:
        with st.spinner("Analyzing failure modes with Groq LPU & rendering A4 Landscape Fishbone..."):
            try:
                client = Groq(api_key=api_key)
                system_prompt = """
You are a Senior QC/QA & QMS Manager in a precision razor blade manufacturing plant.
Analyze the defect and respond strictly with a valid JSON object matching this exact schema:
{
  "severity": "Major",
  "containment": ["Immediate action 1", "Immediate action 2", "Immediate action 3"],
  "five_whys": ["Why 1...", "Why 2...", "Why 3...", "Why 4...", "Why 5 (Root Cause)..."],
  "fishbone": {
    "Man": ["Cause 1", "Cause 2"],
    "Machine": ["Cause 1", "Cause 2"],
    "Material": ["Cause 1", "Cause 2"],
    "Method": ["Cause 1", "Cause 2"],
    "Measurement": ["Cause 1", "Cause 2"],
    "Mother Nature": ["Cause 1", "Cause 2"]
  },
  "corrective_action": "Detailed technical corrective action...",
  "preventive_action": "Systemic ISO 9001 preventive action...",
  "verification": "30-day audit and SPC verification plan..."
}
Keep each Fishbone cause concise (under 38 characters) so it fits cleanly on an A4 engineering diagram.
"""
                user_msg = f"Manufacturing Stage: {stage}\nSeverity: {severity}\nDefect Description: {defect_input}"

                response = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_msg}
                    ],
                    temperature=0.2,
                    response_format={"type": "json_object"}
                )

                raw_json = response.choices[0].message.content
                parsed = json.loads(raw_json)
                parsed["severity"] = severity

                fishbone_png = draw_a4_fishbone(defect_input, stage, parsed.get("fishbone", {}))
                word_bytes = build_a4_word_report(parsed, stage, defect_input, fishbone_png)

                st.session_state["rca_data"] = parsed
                st.session_state["fishbone_png"] = fishbone_png
                st.session_state["word_bytes"] = word_bytes

            except Exception as e:
                st.error(f"Analysis failed: {e}")

# ==========================================
# 7. DISPLAY RESULTS & DOWNLOADS
# ==========================================
if "rca_data" in st.session_state:
    data = st.session_state["rca_data"]
    fishbone_png = st.session_state["fishbone_png"]
    word_bytes = st.session_state["word_bytes"]

    # Top Download Bar (3D Green Buttons)
    dl1, dl2, _ = st.columns([1.4, 1.4, 1.2])
    with dl1:
        st.download_button(
            label="📄 Download A4 Word Report (.docx)",
            data=word_bytes,
            file_name=f"CAPA_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=True
        )
    with dl2:
        st.download_button(
            label="🖼️ Download A4 Fishbone (PNG)",
            data=fishbone_png,
            file_name=f"Fishbone_A4_Landscape_{datetime.now().strftime('%Y%m%d')}.png",
            mime="image/png",
            use_container_width=True
        )

    st.markdown("<br>", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs([
        "🐟 A4 Landscape Fishbone Diagram",
        "🔍 Containment & 5-Whys",
        "📋 ISO 9001 CAPA Plan"
    ])

    with tab1:
        st.markdown('<div class="qms-card"><div class="card-heading">Print-Ready A4 Landscape Ishikawa (6M) Diagram (300 DPI)</div>', unsafe_allow_html=True)
        st.image(fishbone_png, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with tab2:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown('<div class="qms-card qms-card-warn"><div class="card-heading">🚨 Immediate Containment Actions</div>', unsafe_allow_html=True)
            for item in data.get("containment", []):
                st.markdown(f"- **{item}**")
            st.markdown("</div>", unsafe_allow_html=True)

        with c2:
            st.markdown('<div class="qms-card"><div class="card-heading">🧠 5-Whys Root Cause Drill-Down</div>', unsafe_allow_html=True)
            for i, w in enumerate(data.get("five_whys", []), 1):
                st.markdown(f"**Why {i}:** {w}")
            st.markdown("</div>", unsafe_allow_html=True)

    with tab3:
        st.markdown('<div class="qms-card qms-card-green"><div class="card-heading">✅ Corrective Action (Eliminate Root Cause)</div>', unsafe_allow_html=True)
        st.write(data.get("corrective_action", ""))
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="qms-card"><div class="card-heading">🛡️ Preventive Action (Systemic ISO 9001 Control)</div>', unsafe_allow_html=True)
        st.write(data.get("preventive_action", ""))
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="qms-card"><div class="card-heading">📊 Effectiveness Verification Plan (30-Day Audit)</div>', unsafe_allow_html=True)
        st.write(data.get("verification", ""))
        st.markdown("</div>", unsafe_allow_html=True)
