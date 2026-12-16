import io
import json
import re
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

    /* 3D Tactile Buttons (Primary & Download) */
    div.stButton > button, div.stDownloadButton > button {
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
    div.stButton > button:hover, div.stDownloadButton > button:hover {
        background: linear-gradient(180deg, #38bdf8 0%, #0ea5e9 100%);
        transform: translateY(-2px);
        box-shadow: 0 8px 0 #0369a1, 0 14px 22px rgba(14, 165, 233, 0.35) !important;
    }
    div.stButton > button:active, div.stDownloadButton > button:active {
        transform: translateY(4px) !important;
        box-shadow: 0 2px 0 #0369a1, 0 4px 8px rgba(0, 0, 0, 0.4) !important;
    }

    /* Green 3D Accent for Download Buttons */
    div.stDownloadButton > button {
        background: linear-gradient(180deg, #22c55e 0%, #16a34a 100%) !important;
        box-shadow: 0 6px 0 #15803d, 0 10px 18px rgba(0, 0, 0, 0.45) !important;
    }
    div.stDownloadButton > button:hover {
        background: linear-gradient(180deg, #4ade80 0%, #22c55e 100%) !important;
        box-shadow: 0 8px 0 #15803d, 0 14px 22px rgba(34, 197, 94, 0.35) !important;
    }
    div.stDownloadButton > button:active {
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

        # Sub-causes (horizontal branches off diagonal rib)
        # Match dictionary key loosely
        causes = []
        for k, v in fishbone_data.items():
            if cat_key.split()[0].lower() in k.lower():
                causes = v
                break

        offsets = [0.30, 0.62, 0.88] if is_top else [0.30, 0.62, 0.88]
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
