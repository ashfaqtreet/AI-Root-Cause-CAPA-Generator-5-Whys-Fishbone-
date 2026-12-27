"""Generate the investigation diagram and editable Word CAPA report."""
import io
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
from PIL import Image
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from rca_core import SIX_M, SIX_M_LABELS, ACTION_FIELDS, readiness_status

def draw_a4_fishbone(defect_title, stage, fishbone_data, date=""):
    """Render a printable 6M overview, with full causes retained in the register."""
    from matplotlib.figure import Figure

    fig = Figure(figsize=(11.69, 8.27), dpi=180, facecolor="white")
    ax = fig.add_axes([.035, .045, .93, .91])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 70)
    ax.axis("off")
    ax.add_patch(patches.Rectangle((.5, .5), 99, 69, linewidth=1.3,
                                   edgecolor="#1e293b", facecolor="none"))
    ax.add_patch(patches.Rectangle((.5, 62), 99, 7.5, facecolor="#102a43"))
    ax.text(3, 66.7, "EdgeGuard AI  |  6M ISHIKAWA — POSSIBLE CAUSES",
            color="white", fontsize=14, weight="bold", va="center")
    ax.text(3, 64, textwrap.shorten(str(stage), width=85, placeholder="…"),
            color="#bae6fd", fontsize=9, va="center")
    ax.text(97, 64, date, color="#bae6fd", fontsize=9, ha="right", va="center")
    spine = 33.5
    ax.annotate("", xy=(77, spine), xytext=(3, spine),
                arrowprops=dict(arrowstyle="->", lw=2.5, color="#102a43"))
    ax.add_patch(patches.FancyBboxPatch((78, 24.5), 19, 18,
                 boxstyle="round,pad=.35", linewidth=1.7, edgecolor="#b91c1c", facecolor="#fff1f2"))
    ax.text(87.5, 40, "EFFECT / DEFECT", color="#b91c1c", fontsize=9, weight="bold", ha="center")
    short_effect = textwrap.shorten(" ".join(str(defect_title).split()), width=100, placeholder="…")
    ax.text(87.5, 32.7, textwrap.fill(short_effect, width=19), color="#142238",
            fontsize=8, weight="bold", ha="center", va="center", zorder=4)
    for index, key in enumerate(SIX_M):
        x = 3 + (index % 3) * 25
        top = index < 3
        label_y = 58 if top else 8
        root_x = x + 22
        ax.plot([x + 13, root_x], [label_y, spine], color="#0284c7", lw=1.7)
        ax.add_patch(patches.FancyBboxPatch((x, label_y - 1.8), 23, 3.6,
                     boxstyle="round,pad=.12", edgecolor="#0369a1", facecolor="#e0f2fe", zorder=3))
        ax.text(x + 11.5, label_y, SIX_M_LABELS[key], color="#0c4a6e",
                fontsize=8, weight="bold", ha="center", va="center", zorder=4)
        causes = fishbone_data.get(key, [])
        for i, cause in enumerate(causes[:3] or ["Not entered"]):
            ry = (51.5 - i * 6.5) if top else (15 + i * 6.5)
            frac = (ry - 1.3 - label_y) / (spine - label_y)
            rx = x + 13 + frac * 9
            ax.plot([x + .7, rx], [ry - 1.3, ry - 1.3], color="#94a3b8", lw=.8)
            short = textwrap.shorten(" ".join(str(cause).split()), width=33, placeholder="…")
            ax.text(x + .6, ry + .1, textwrap.fill(short, width=20), color="#24364b",
                    fontsize=7.7, va="center")
    ax.text(3, 2.7, "Overview: up to 3 abbreviated candidates per category. Full cause register in the Word report.",
            color="#475569", fontsize=8, va="center")
    out = io.BytesIO()
    fig.savefig(out, format="png", dpi=180)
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


def add_fishbone_page(doc, defect_desc, stage, fishbone, fishbone_png, date):
    """Place the exact same rendered fishbone graphic used by the Streamlit preview,
    followed by a Word-native, editable cause register."""
    with Image.open(io.BytesIO(fishbone_png)) as im:
        w_px, h_px = im.size
    # Fit inside the landscape A4 printable area so the picture never spills to a blank page.
    pic_width = min(10.7, 6.85 * w_px / h_px)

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
    mr = meta.add_run(f"Process: {stage}    |    Problem: {defect_desc}    |    Date: {date}")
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


def build_a4_word_report(data, meta, fishbone_png):
    stage = meta["stage"]
    defect_desc = meta["defect"]
    problem_type = meta["problem_type"]
    date = meta["date"]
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
    sr = sub.add_run("ISO 9001:2015 | Razor Blade Manufacturing | Draft for investigation and approval")
    sr.font.size = Pt(9)
    sr.font.color.rgb = RGBColor(2, 132, 199)

    meta_table = doc.add_table(rows=4, cols=4)
    meta_table.style = "Table Grid"
    rows = [
        ("Document ID", meta["id"], "Date", date),
        ("Process Stage", stage, "Problem Type", problem_type),
        ("Severity", data.get("severity", "Major"), "Department", "QC / QA & QMS"),
        ("Status", "Open – Draft pending approval", "Reference", meta.get("reference") or "Not entered"),
    ]
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            set_cell_text(meta_table.cell(ri, ci), val, bold=(ci in (0, 2)), size=8)
            if ci in (0, 2):
                shade_cell(meta_table.cell(ri, ci), "E8F1F8")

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

    section("2. OBSERVATIONS AND EVIDENCE AVAILABLE")
    doc.add_paragraph(meta.get("observations") or "No observations entered.")
    doc.add_paragraph(f"Draft source: {meta.get('source', 'Manual draft')}")
    section("3. IMMEDIATE CONTAINMENT ACTION (0–24 HOURS)")
    for item in data.get("containment", []):
        p = doc.add_paragraph(str(item), style="List Bullet")
        for r in p.runs:
            r.font.size = Pt(9)

    section("4. PROPOSED 5-WHYS ROOT CAUSE DRILL-DOWN")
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

    section("5. CAUSE VERIFICATION")
    for label, value in (
        ("Investigation status", data.get("root_status")),
        ("Suspected root cause", data.get("suspected_root_cause")),
        ("Evidence to check", "\n".join(data.get("evidence_to_check", []))),
        ("Investigator-recorded cause", data.get("verified_root_cause")),
        ("Supporting evidence recorded by investigator", data.get("verification_evidence")),
    ):
        para = doc.add_paragraph()
        para.add_run(label + ": ").bold = True
        para.add_run(value or "Not entered")
    doc.add_paragraph("Investigator-recorded verification is not QMS approval. Confirm evidence and authorize closure separately.")
    section("6. CORRECTIVE & PREVENTIVE ACTION PLAN")
    ct = doc.add_table(rows=1, cols=3)
    ct.style = "Table Grid"
    for i, h in enumerate(["Action Type", "Action Description", "Owner / Target / Follow-up"]):
        set_cell_text(ct.cell(0, i), h, True, "FFFFFF", 8)
        shade_cell(ct.cell(0, i), "164E73")
    action_rows = []
    for key, label in ACTION_FIELDS:
        assignment = data.get("assignments", {}).get(key, {})
        owner = assignment.get("owner") or "Not assigned"
        target = assignment.get("target") or "Not scheduled"
        status = assignment.get("status", "Not started")
        completed_on = assignment.get("completed_on") or "Not entered"
        proof = assignment.get("completion_evidence") or "Not entered"
        follow_up = f"Owner: {owner}\nTarget: {target}\nStatus: {status}\nCompleted: {completed_on}\nEvidence: {proof}"
        action_rows.append((label, data.get(key) or "Not entered", follow_up))
    for vals in action_rows:
        cells = ct.add_row().cells
        for i, val in enumerate(vals):
            set_cell_text(cells[i], val, bold=(i == 0), size=8)

    section("7. EFFECTIVENESS MONITORING & CLOSURE READINESS")
    for label, value in (
        ("Assessment outcome", data.get("effectiveness_outcome", "Pending")),
        ("Assessment date", data.get("effectiveness_date")),
        ("Actual effectiveness evidence", data.get("effectiveness_evidence")),
        ("QMS readiness", readiness_status(data)),
    ):
        para = doc.add_paragraph()
        para.add_run(label + ": ").bold = True
        para.add_run(value or "Not entered")
    doc.add_paragraph("Readiness is an indication only. QMS approval and formal closure require authorized review.")
    section("8. QMS APPROVAL & SIGN-OFF")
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
    add_fishbone_page(doc, defect_desc, stage, data.get("fishbone", {}), fishbone_png, date)

    out = io.BytesIO()
    doc.save(out)
    out.seek(0)
    return out.getvalue()


