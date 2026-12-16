
import streamlit as st
import json
import re
from datetime import datetime
from groq import Groq

# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="AI Root Cause & CAPA Generator",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# CUSTOM STYLING
# ============================================================

st.markdown("""
<style>
    .main-header {
        font-size: 32px;
        font-weight: 700;
        color: #17365D;
        margin-bottom: 5px;
    }
    .sub-header {
        color: #64748b;
        font-size: 15px;
        margin-bottom: 25px;
    }
    .section-header {
        color: #17365D;
        font-size: 21px;
        font-weight: 600;
        margin-top: 15px;
    }
    .stButton > button {
        background-color: #17365D;
        color: white;
        border-radius: 8px;
        height: 48px;
        font-weight: 600;
        width: 100%;
    }
    .stButton > button:hover {
        background-color: #24578a;
        color: white;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================
# APPLICATION HEADER
# ============================================================

st.markdown(
    '<div class="main-header">🏭 AI Root Cause & CAPA Generator</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-header">'
    'Precision Engineering | Razor Blade Manufacturing | '
    'AI-Powered Quality Analysis'
    '</div>',
    unsafe_allow_html=True
)

st.divider()

# ============================================================
# SIDEBAR - API CONFIGURATION
# ============================================================

st.sidebar.title("⚙️ Application Settings")
st.sidebar.markdown("### Groq API Configuration")

api_key = ""

try:
    api_key = st.secrets["GROQ_API_KEY"]
except Exception:
    api_key = ""

if not api_key:
    api_key = st.sidebar.text_input(
        "Enter Groq API Key",
        type="password",
        placeholder="gsk_..."
    )

if api_key:
    st.sidebar.success("API key provided.")
else:
    st.sidebar.warning("Please provide your Groq API key.")

st.sidebar.divider()

st.sidebar.markdown("### About This Application")
st.sidebar.write(
    "This AI-powered quality management assistant helps "
    "identify manufacturing defects, investigate root causes, "
    "generate corrective and preventive actions, and visualize "
    "potential causes using the 6M Fishbone methodology."
)

st.sidebar.markdown("**AI Model:** llama-3.3-70b-versatile")
st.sidebar.markdown("**API Provider:** Groq")
st.sidebar.markdown("**Industry:** Precision Engineering")

# ============================================================
# USER INPUTS
# ============================================================

st.markdown("### 🔍 Manufacturing Defect Investigation")

col1, col2 = st.columns([1, 1])

with col1:
    manufacturing_stage = st.selectbox(
        "Manufacturing Stage",
        [
            "Stamping",
            "Heat Treatment",
            "Grinding/Honing",
            "Sputtering/Coating",
            "PTFE Coating",
            "Final QC/Packaging"
        ]
    )

with col2:
    st.info(
        "Select the manufacturing stage where the defect "
        "was identified or is suspected to have originated."
    )

defect_description = st.text_area(
    "Defect Description",
    placeholder=(
        "Example: Micro-chipping on cutting edge after finish "
        "grinding, 3.2% rejection rate on Line 2"
    ),
    height=130
)

st.caption(
    "Tip: Include defect symptoms, machine/line number, "
    "rejection rate, batch details, and when the issue occurred "
    "if this information is available."
)

generate_button = st.button(
    "🚀 Generate CAPA & Fishbone Diagram",
    use_container_width=True
)

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def extract_json(response_text):
    """
    Extract JSON from an AI response.
    Handles optional Markdown code fences.
    """
    cleaned = response_text.strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE
    )

    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Attempt to extract the JSON object from surrounding text.
    start = cleaned.find("{")
    end = cleaned.rfind("}")

    if start != -1 and end > start:
        return json.loads(cleaned[start:end + 1])

    raise ValueError("The AI response did not contain valid JSON.")


def extract_dot_code(dot_text):
    """
    Clean Graphviz DOT output.
    Removes Markdown fences and extracts a complete graph
    while respecting quoted strings and braces.
    """
    if not isinstance(dot_text, str):
        raise ValueError("Fishbone DOT output is not a string.")

    cleaned = dot_text.strip()

    cleaned = re.sub(
        r"^```(?:dot|graphviz)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE
    )

    cleaned = re.sub(r"\s*```$", "", cleaned)

    # Find the beginning of a directed or undirected graph.
    match = re.search(
        r"\b(?:strict\s+)?(?:digraph|graph)\b",
        cleaned,
        flags=re.IGNORECASE
    )

    if not match:
        raise ValueError("No valid Graphviz graph declaration found.")

    start = match.start()
    opening_brace = cleaned.find("{", match.end())

    if opening_brace == -1:
        raise ValueError("Graphviz opening brace is missing.")

    # Find matching closing brace.
    depth = 0
    in_string = False
    escaped = False
    closing_brace = -1

    for i in range(opening_brace, len(cleaned)):
        char = cleaned[i]

        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1

            if depth == 0:
                closing_brace = i
                break

    if closing_brace == -1:
        raise ValueError("Graphviz closing brace is missing.")

    dot = cleaned[start:closing_brace + 1].strip()

    if not re.search(r"\b(?:digraph|graph)\b", dot):
        raise ValueError("Invalid Graphviz DOT declaration.")

    return dot


def build_prompt(stage, defect):
    """
    Build the prompt for the Groq AI model.
    """

    return f"""
You are a senior Quality Assurance Engineer and Root Cause
Analysis specialist working in precision razor blade manufacturing.

Your task is to perform a detailed, technically realistic
manufacturing defect investigation and generate a professional
CAPA (Corrective and Preventive Action) report.

MANUFACTURING STAGE:
{stage}

DEFECT DESCRIPTION:
{defect}

IMPORTANT INSTRUCTIONS:

1. Analyze the defect specifically in the context of precision
   razor blade manufacturing.

2. Do not assume that a suspected cause is a confirmed cause.
   Clearly distinguish hypotheses from verified root causes.

3. Generate the following sections:

A. IMMEDIATE CONTAINMENT:
- Actions to isolate affected products.
- Batch/lot traceability.
- Production inspection and temporary controls.
- Risk assessment and customer protection where applicable.

B. FIVE WHYS ANALYSIS:
- Exactly five sequential Why questions and answers.
- Each answer must logically lead to the next Why.
- Focus on process and system-related root causes.
- Avoid blaming individual operators.
- State when evidence is required to confirm a hypothesis.

C. CORRECTIVE ACTION:
- Specific actions addressing the identified root cause.
- Responsible department or role.
- Suggested implementation timeline.

D. PREVENTIVE ACTION:
- Actions to prevent recurrence.
- Process improvements, SOP updates, training,
  maintenance, or control-plan improvements where relevant.

E. EFFECTIVENESS VERIFICATION:
- Measurable KPIs.
- Acceptance criteria.
- Verification period.
- Audit or inspection method.

F. FISHBONE DIAGRAM:
Create a valid Graphviz DOT directed graph representing
a left-to-right Ishikawa (Fishbone) diagram.

The diagram MUST:
- Use exactly these six main categories:
  Man, Machine, Material, Method, Measurement, Mother Nature.
- Include exactly TWO specific, technically relevant
  potential causes under each category.
- Connect all six category branches and their causes
  to one central/main defect node.
- Include the main defect as the effect/head of the fishbone.
- Use meaningful labels and a professional layout.
- Use valid Graphviz DOT syntax.
- Use rankdir=LR.
- Use simple node identifiers without spaces.
- Use quoted labels for text containing spaces or punctuation.
- Include appropriate nodes, edges, and styling.
- Do not include Markdown backticks around the DOT code.

For the two causes under each category, use realistic
examples related to razor blade manufacturing.

Return ONLY a valid JSON object with this exact structure:

{{
  "immediate_containment": [
    "Action 1",
    "Action 2",
    "Action 3"
  ],
  "five_whys": [
    {{
      "why": "Why 1 question?",
      "answer": "Detailed answer"
    }},
    {{
      "why": "Why 2 question?",
      "answer": "Detailed answer"
    }},
    {{
      "why": "Why 3 question?",
      "answer": "Detailed answer"
    }},
    {{
      "why": "Why 4 question?",
      "answer": "Detailed answer"
    }},
    {{
      "why": "Why 5 question?",
      "answer": "Detailed answer"
    }}
  ],
  "root_cause_summary": "Summary of the suspected root cause and evidence required",
  "corrective_action": [
    "Action 1",
    "Action 2"
  ],
  "preventive_action": [
    "Action 1",
    "Action 2"
  ],
  "effectiveness_verification": [
    "Verification measure 1",
    "Verification measure 2"
  ],
  "fishbone_dot": "Complete Graphviz DOT code as a JSON string"
}}

Return valid JSON only. Do not add explanations outside JSON.
"""


# ============================================================
# GROQ API CALL
# ============================================================

def generate_capa(stage, defect, key):

    client = Groq(api_key=key)

    prompt = build_prompt(stage, defect)

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an expert precision manufacturing "
                    "quality engineer specializing in RCA, CAPA, "
                    "5-Whys and Ishikawa analysis. Return valid "
                    "JSON only, following the user's exact schema."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2,
        max_tokens=8000,
        response_format={"type": "json_object"}
    )

    response_text = response.choices[0].message.content

    if not response_text:
        raise ValueError("The AI returned an empty response.")

    return extract_json(response_text)


# ============================================================
# REPORT GENERATOR
# ============================================================

def create_markdown_report(data, stage, defect):

    date_time = datetime.now().strftime("%d-%m-%Y %H:%M")

    report = f"""
# AI ROOT CAUSE ANALYSIS & CAPA REPORT

**Industry:** Precision Engineering - Razor Blade Manufacturing

**Manufacturing Stage:** {stage}

**Date Generated:** {date_time}

---

## 1. DEFECT DESCRIPTION

{defect}

---

## 2. IMMEDIATE CONTAINMENT

"""

    for index, action in enumerate(
        data.get("immediate_containment", []), 1
    ):
        report += f"{index}. {action}\n"

    report += "\n---\n\n## 3. FIVE WHYS ROOT CAUSE ANALYSIS\n\n"

    for index, item in enumerate(data.get("five_whys", []), 1):
        report += (
            f"### Why {index}: {item.get('why', '')}\n\n"
            f"**Answer:** {item.get('answer', '')}\n\n"
        )

    report += (
        "---\n\n## 4. ROOT CAUSE SUMMARY\n\n"
        + data.get("root_cause_summary", "Not provided")
        + "\n\n---\n\n## 5. CORRECTIVE ACTION\n\n"
    )

    for index, action in enumerate(
        data.get("corrective_action", []), 1
    ):
        report += f"{index}. {action}\n"

    report += "\n---\n\n## 6. PREVENTIVE ACTION\n\n"

    for index, action in enumerate(
        data.get("preventive_action", []), 1
    ):
        report += f"{index}. {action}\n"

    report += "\n---\n\n## 7. EFFECTIVENESS VERIFICATION\n\n"

    for index, action in enumerate(
        data.get("effectiveness_verification", []), 1
    ):
        report += f"{index}. {action}\n"

    report += (
        "\n---\n\n"
        "**Note:** AI-generated findings are proposed investigation "
        "hypotheses and actions. Confirm root causes through "
        "production data, inspection, testing and engineering review "
        "before implementing permanent changes.\n"
    )

    return report


# ============================================================
# MAIN APPLICATION LOGIC
# ============================================================

if generate_button:

    if not api_key:
        st.error(
            "Please enter your Groq API key in the sidebar "
            "before generating the report."
        )

    elif not defect_description.strip():
        st.warning("Please enter a defect description.")

    else:

        with st.spinner(
            "🤖 AI is investigating the manufacturing defect "
            "and preparing your CAPA report..."
        ):

            try:

                result = generate_capa(
                    manufacturing_stage,
                    defect_description.strip(),
                    api_key
                )

                # Validate the required sections.
                required_keys = [
                    "immediate_containment",
                    "five_whys",
                    "root_cause_summary",
                    "corrective_action",
                    "preventive_action",
                    "effectiveness_verification",
                    "fishbone_dot"
                ]

                missing_keys = [
                    key for key in required_keys
                    if key not in result
                ]

                if missing_keys:
                    raise ValueError(
                        "The AI response is missing required "
                        f"sections: {', '.join(missing_keys)}"
                    )

                # Clean and extract Graphviz DOT code.
                fishbone_dot = extract_dot_code(
                    result["fishbone_dot"]
                )

                # Generate downloadable Markdown report.
                report = create_markdown_report(
                    result,
                    manufacturing_stage,
                    defect_description.strip()
                )

                # Store results in session state.
                st.session_state["capa_result"] = result
                st.session_state["fishbone_dot"] = fishbone_dot
                st.session_state["capa_report"] = report
                st.session_state["last_stage"] = manufacturing_stage
                st.session_state["last_defect"] = defect_description.strip()

                st.success(
                    "CAPA report and Fishbone analysis generated successfully!"
                )

            except Exception as e:

                st.error(
                    f"Unable to generate the CAPA report: {str(e)}"
                )

                st.info(
                    "Please check your Groq API key, internet "
                    "connection, model availability, and try again."
                )


# ============================================================
# DISPLAY RESULTS USING STREAMLIT TABS
# ============================================================

if "capa_result" in st.session_state:

    data = st.session_state["capa_result"]

    st.divider()

    st.markdown("## 📊 AI Investigation Results")

    tab1, tab2, tab3 = st.tabs([
        "📋 5-Whys & CAPA Plan",
        "🐟 Visual Fishbone (6M)",
        "📥 Export Report"
    ])

    # --------------------------------------------------------
    # TAB 1: 5 WHYS & CAPA PLAN
    # --------------------------------------------------------

    with tab1:

        st.markdown("### 1. Immediate Containment")

        for index, action in enumerate(
            data["immediate_containment"], 1
        ):
            st.markdown(f"**{index}.** {action}")

        st.divider()

        st.markdown("### 2. Five Whys Analysis")

        for index, item in enumerate(data["five_whys"], 1):

            with st.expander(
                f"Why {index}: {item.get('why', '')}",
                expanded=True
            ):
                st.write(item.get("answer", ""))

        st.divider()

        st.markdown("### 3. Root Cause Summary")

        st.info(data["root_cause_summary"])

        st.divider()

        col1, col2 = st.columns(2)

        with col1:

            st.markdown("### 4. Corrective Action")

            for index, action in enumerate(
                data["corrective_action"], 1
            ):
                st.markdown(f"**{index}.** {action}")

        with col2:

            st.markdown("### 5. Preventive Action")

            for index, action in enumerate(
                data["preventive_action"], 1
            ):
                st.markdown(f"**{index}.** {action}")

        st.divider()

        st.markdown("### 6. Effectiveness Verification")

        for index, action in enumerate(
            data["effectiveness_verification"], 1
        ):
            st.markdown(f"**{index}.** {action}")

        st.warning(
            "Engineering Note: The AI-generated root causes are "
            "potential explanations, not confirmed findings. "
            "Validate them using inspection records, machine data, "
            "material analysis and controlled trials."
        )

    # --------------------------------------------------------
    # TAB 2: VISUAL FISHBONE DIAGRAM
    # --------------------------------------------------------

    with tab2:

        st.markdown("### 🐟 Ishikawa Fishbone Diagram (6M)")

        st.write(
            "The following diagram illustrates potential causes "
            "of the manufacturing defect across the six major "
            "quality investigation categories."
        )

        try:

            st.graphviz_chart(
                st.session_state["fishbone_dot"],
                use_container_width=True
            )

        except Exception as e:

            st.error(
                "Unable to render the Fishbone Diagram."
            )

            st.caption(f"Graphviz error: {str(e)}")

            with st.expander("View Generated DOT Code"):
                st.code(
                    st.session_state["fishbone_dot"],
                    language="dot"
                )

        st.caption(
            "6M Categories: Man | Machine | Material | "
            "Method | Measurement | Mother Nature"
        )

    # --------------------------------------------------------
    # TAB 3: EXPORT REPORT
    # --------------------------------------------------------

    with tab3:

        st.markdown("### 📄 CAPA Investigation Report")

        st.write(
            "Review the complete AI-generated report below. "
            "You can download it for documentation and further review."
        )

        report = st.session_state["capa_report"]

        st.markdown(report)

        st.divider()

        col1, col2 = st.columns(2)

        with col1:

            st.download_button(
                label="⬇️ Download Markdown Report",
                data=report,
                file_name="Razor_Blade_CAPA_Report.md",
                mime="text/markdown",
                use_container_width=True
            )

        with col2:

            st.download_button(
                label="⬇️ Download Text Report",
                data=report,
                file_name="Razor_Blade_CAPA_Report.txt",
                mime="text/plain",
                use_container_width=True
            )

# ============================================================
# FOOTER
# ============================================================

st.divider()

st.markdown(
    """
    <div style="text-align:center; color:gray; font-size:13px;">
        AI Root Cause & CAPA Generator |
        Precision Engineering - Razor Blade Manufacturing
        <br>
        Powered by Streamlit & Groq AI
    </div>
    """,
    unsafe_allow_html=True
)
