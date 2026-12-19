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
        st.markdown("<div class='panel'><h3>6M Ishikawa diagram preview</h3><p>The Word report uses this same fishbone graphic. Its individual causes are also provided in an editable Word cause register on the following page.</p></div>", unsafe_allow_html=True)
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
