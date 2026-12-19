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
                st.session_state["rca_meta"] = {
                    "stage": stage,
                    "problem_type": problem_type,
                    "defect": defect_input,
                }
            except Exception as exc:
                st.error(f"Analysis failed: {exc}")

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

    tab1, tab2, tab3 = st.tabs(
        ["🐟 6
