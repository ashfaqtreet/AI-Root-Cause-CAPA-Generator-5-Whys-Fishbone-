import os
import json
import base64
import html
from io import BytesIO
from typing import Any, Dict, List

import streamlit as st
from groq import Groq
from PIL import Image, ImageOps

# ------------------------------------------------------------
# CropSaathi AI | Crop leaf screening and farmer support
# ------------------------------------------------------------
APP_TITLE = "CropSaathi AI"
DEFAULT_VISION_MODEL = "qwen/qwen3.8-27b"
DEFAULT_CHAT_MODEL = "openai/gpt-oss-120b"
# Groq on_demand tier limits output to 1000 tokens/min for some models, so keep replies short.
DEFAULT_VISION_MAX_TOKENS = 700
DEFAULT_CHAT_MAX_TOKENS = 700

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------- Theme -------------------------
THEMES = {
    "Dark": {
        "bg1": "#06120D", "bg2": "#0D2A1C", "glow1": "rgba(32,201,130,.22)", "glow2": "rgba(56,140,255,.14)",
        "sidebar": "linear-gradient(180deg,#0A1F15 0%,#07150E 100%)",
        "surface": "rgba(255,255,255,.065)", "surface-solid": "#10291C",
        "border": "rgba(255,255,255,.15)", "text": "#EAF6EE", "heading": "#FFFFFF",
        "muted": "#A9C7B5", "accent": "#3DDC97", "accent2": "#14A06A", "on-accent": "#03150C",
        "input-bg": "#0C2216", "shadow": "rgba(0,0,0,.40)", "btn-shadow": "rgba(61,220,151,.28)",
    },
    "Light": {
        "bg1": "#F4F9F5", "bg2": "#E2F0E7", "glow1": "rgba(32,201,130,.20)", "glow2": "rgba(56,140,255,.10)",
        "sidebar": "linear-gradient(180deg,#FFFFFF 0%,#EAF4EE 100%)",
        "surface": "#FFFFFF", "surface-solid": "#FFFFFF",
        "border": "#C7DDCF", "text": "#173323", "heading": "#062A18",
        "muted": "#4A6657", "accent": "#0B7A4B", "accent2": "#075F3A", "on-accent": "#FFFFFF",
        "input-bg": "#FFFFFF", "shadow": "rgba(15,70,40,.14)", "btn-shadow": "rgba(11,122,75,.30)",
    },
}
theme_name = st.session_state.get("theme_mode", "Dark")
if theme_name not in THEMES:
    theme_name = "Dark"
_vars = "".join(f"--{k}:{v};" for k, v in THEMES[theme_name].items())

STATIC_CSS = """
html, body, .stApp, button, input, textarea, select {
    font-family: system-ui, -apple-system, 'Segoe UI', Roboto, 'Noto Naskh Arabic', 'Segoe UI Historic', Tahoma, sans-serif;
}
.stApp {
    background:
        radial-gradient(900px 520px at 6% -6%, var(--glow1), transparent 60%),
        radial-gradient(800px 480px at 100% 0%, var(--glow2), transparent 55%),
        linear-gradient(160deg, var(--bg1), var(--bg2));
    color: var(--text);
}
#MainMenu, footer { visibility: hidden; }
[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2rem; max-width: 1180px; }

/* ---------- Text colours: always contrast with the background ---------- */
.stApp p, .stApp li, .stApp label, .stApp span,
.stApp [data-testid="stMarkdownContainer"] *,
.stApp [data-testid="stCaptionContainer"] *,
.stApp [data-testid="stWidgetLabel"] *,
.stApp [role="radiogroup"] *,
[data-testid="stSpinner"] * { color: var(--text); }
.stApp [data-testid="stCaptionContainer"] * { color: var(--muted); }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
.stApp [data-testid="stMarkdownContainer"] h1, .stApp [data-testid="stMarkdownContainer"] h2,
.stApp [data-testid="stMarkdownContainer"] h3 {
    color: var(--heading) !important;
    font-weight: 800;
    letter-spacing: -0.02em;
}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {
    background: var(--sidebar);
    border-right: 1px solid var(--border);
}
[data-testid="stSidebar"] * { color: var(--text); }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * { color: var(--muted); }
[data-testid="stSidebar"] hr { border-color: var(--border); }

/* ---------- Hero ---------- */
.hero {
    position: relative; overflow: hidden; border-radius: 28px;
    padding: 2.1rem 2.2rem; margin: 0 0 1.4rem 0;
    background: linear-gradient(120deg, #053E28 0%, #0B6A42 55%, #12945A 100%);
    border: 1px solid rgba(255,255,255,.22);
    box-shadow: 0 22px 55px rgba(4,60,35,.45);
}
.hero::before {
    content: ""; position: absolute; width: 360px; height: 360px; right: -90px; top: -140px;
    background: radial-gradient(circle, rgba(120,255,190,.40), transparent 65%);
}
.hero::after {
    content: ""; position: absolute; width: 260px; height: 260px; left: 30%; bottom: -160px;
    background: radial-gradient(circle, rgba(90,170,255,.28), transparent 65%);
}
.hero .eyebrow { color: #A5F5CC !important; letter-spacing: .16em; font-size: .78rem; font-weight: 800; position: relative; z-index: 1; }
.hero h1 {
    color: #FFFFFF !important; position: relative; z-index: 1;
    font-size: clamp(2.1rem, 4.6vw, 3.2rem); font-weight: 850; margin: .35rem 0 .5rem 0; letter-spacing: -.03em;
}
.hero p { color: #E6F9EE !important; max-width: 40rem; font-size: 1.06rem; line-height: 1.6; position: relative; z-index: 1; margin: 0; }
.hero-art { position: absolute; right: 2rem; top: 50%; transform: translateY(-50%); z-index: 1; opacity: .95; }
@media (max-width: 820px) { .hero-art { display: none; } .hero { padding: 1.5rem 1.3rem; } }

/* ---------- Technology chips ---------- */
.tech-row { display: flex; flex-wrap: wrap; gap: .55rem; margin-top: 1.25rem; position: relative; z-index: 1; }
.tech {
    display: inline-flex; align-items: center; gap: .5rem;
    padding: .34rem .85rem .34rem .4rem; border-radius: 999px;
    background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.28);
    color: #FFFFFF !important; font-weight: 700; font-size: .82rem;
}
.tech svg { width: 22px; height: 22px; flex: none; }
.tech-foot { display: flex; flex-wrap: wrap; gap: .55rem; justify-content: center; margin: .6rem 0 .2rem; }
.tech-foot .tech { background: var(--surface); border: 1px solid var(--border); color: var(--text) !important; }
.tech-foot .tech span { color: var(--text) !important; }
.tech span { color: inherit !important; }

/* ---------- Section titles and cards ---------- */
.sec-title {
    display: flex; align-items: center; gap: .65rem; margin: .4rem 0 .35rem 0;
    font-size: 1.75rem; font-weight: 850; letter-spacing: -.02em; color: var(--heading) !important;
}
.sec-title::before {
    content: ""; width: 7px; height: 1.7rem; border-radius: 6px;
    background: linear-gradient(180deg, var(--accent), var(--accent2));
}
.sec-sub { color: var(--muted) !important; margin: 0 0 1rem 0; font-size: 1rem; }
.card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 20px;
    padding: 1.15rem 1.3rem; margin: .3rem 0 1rem 0;
    box-shadow: 0 12px 32px var(--shadow);
}
.card h3 { color: var(--heading) !important; margin: .25rem 0 .55rem 0; font-size: 1.15rem; font-weight: 800; }
.card p, .card li, .card div { color: var(--text); }
.card ul, .card ol { margin: .3rem 0 0 1.15rem; padding: 0; }
.card li { margin: .3rem 0; line-height: 1.6; color: var(--text) !important; }
.label { color: var(--accent) !important; font-size: .74rem; font-weight: 800; letter-spacing: .13em; text-transform: uppercase; }
.value { color: var(--heading) !important; font-size: 1.4rem; font-weight: 800; margin-top: .25rem; line-height: 1.3; }
.pill {
    display: inline-block; padding: .28rem .8rem; border-radius: 999px; font-weight: 700; font-size: .8rem;
    background: var(--surface); color: var(--accent) !important; border: 1px solid var(--accent);
}
.kv { display: flex; gap: .6rem; padding: .5rem 0; border-top: 1px solid var(--border); }
.kv:first-child { border-top: none; }
.kv b { color: var(--heading) !important; min-width: 9.5rem; }
.kv span { color: var(--text) !important; }
.step { display: flex; gap: .9rem; align-items: flex-start; padding: .6rem 0; }
.step .num {
    flex: none; width: 2.1rem; height: 2.1rem; border-radius: 12px; display: grid; place-items: center;
    background: linear-gradient(135deg, var(--accent), var(--accent2)); color: var(--on-accent) !important; font-weight: 850;
}
.step b { color: var(--heading) !important; display: block; font-size: 1.02rem; }
.step span { color: var(--muted) !important; font-size: .94rem; }
.note { border-left: 4px solid var(--accent); padding: .65rem .9rem; border-radius: 10px; background: var(--surface); margin: .4rem 0 1rem; }
.note, .note * { color: var(--text) !important; }
.footer-note { color: var(--muted) !important; font-size: .84rem; text-align: center; padding: .6rem 0 1rem; }

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"] {
    gap: .35rem; background: var(--surface); padding: .35rem; border-radius: 16px; border: 1px solid var(--border);
}
.stTabs [data-baseweb="tab"] { border-radius: 12px; padding: .55rem 1.05rem; height: auto; background: transparent; }
.stTabs [data-baseweb="tab"] * { color: var(--muted) !important; font-weight: 700 !important; }
.stTabs [aria-selected="true"] { background: linear-gradient(135deg, var(--accent), var(--accent2)) !important; }
.stTabs [aria-selected="true"] * { color: var(--on-accent) !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

/* ---------- Inputs ---------- */
.stTextInput input, .stTextArea textarea {
    background: var(--input-bg) !important; color: var(--text) !important;
    border: 1px solid var(--border) !important; border-radius: 12px !important;
}
div[data-baseweb="input"], div[data-baseweb="base-input"] { background: var(--input-bg) !important; border-radius: 12px !important; }
.stTextInput input::placeholder, .stTextArea textarea::placeholder { color: var(--muted) !important; opacity: .85 !important; }
div[data-baseweb="select"] > div {
    background: var(--input-bg) !important; border: 1px solid var(--border) !important; border-radius: 12px !important;
}
div[data-baseweb="select"] * { color: var(--text) !important; }
div[data-baseweb="select"] svg { fill: var(--muted) !important; }
div[data-baseweb="popover"] ul, div[data-baseweb="menu"] { background: var(--surface-solid) !important; }
div[data-baseweb="popover"] li, div[data-baseweb="popover"] li * { color: var(--text) !important; background: transparent !important; }
div[data-baseweb="popover"] li:hover { background: var(--surface) !important; }

[data-testid="stFileUploaderDropzone"] {
    background: var(--input-bg) !important; border: 2px dashed var(--accent) !important; border-radius: 18px !important;
}
[data-testid="stFileUploader"] * { color: var(--text) !important; }
[data-testid="stFileUploader"] small { color: var(--muted) !important; }
[data-testid="stFileUploaderDropzone"] button {
    background: linear-gradient(135deg, var(--accent), var(--accent2)) !important; border: none !important; border-radius: 10px !important;
}
[data-testid="stFileUploaderDropzone"] button * { color: var(--on-accent) !important; }

/* ---------- Buttons ---------- */
.stButton > button, .stDownloadButton > button {
    background: linear-gradient(135deg, var(--accent), var(--accent2)) !important;
    border: 0 !important; border-radius: 13px !important; font-weight: 750 !important;
    padding: .68rem 1.2rem !important; box-shadow: 0 10px 24px var(--btn-shadow) !important;
    transition: transform .15s ease, filter .15s ease, box-shadow .15s ease;
}
.stButton > button *, .stDownloadButton > button * { color: var(--on-accent) !important; }
.stButton > button:hover, .stDownloadButton > button:hover { transform: translateY(-2px); filter: brightness(1.07); }
.stButton > button:active { transform: translateY(1px); }
.stButton > button:disabled { opacity: .42; box-shadow: none !important; }

/* ---------- Alerts, chat, code ---------- */
[data-testid="stAlert"] { background: var(--surface) !important; border: 1px solid var(--border) !important; border-radius: 14px !important; }
[data-testid="stAlert"] * { color: var(--text) !important; }
[data-testid="stChatMessage"] {
    background: var(--surface); border: 1px solid var(--border); border-radius: 18px; padding: .85rem 1rem;
}
[data-testid="stChatMessage"] * { color: var(--text) !important; }
[data-testid="stBottom"], [data-testid="stBottom"] > div { background: transparent !important; }
[data-testid="stChatInput"] { background: var(--input-bg) !important; border: 1px solid var(--border) !important; border-radius: 16px !important; }
[data-testid="stChatInput"] textarea { color: var(--text) !important; background: transparent !important; }
[data-testid="stChatInput"] textarea::placeholder { color: var(--muted) !important; }
[data-testid="stCode"] pre, .stCodeBlock pre { background: var(--input-bg) !important; }
[data-testid="stCode"] *, .stCodeBlock * { color: var(--text) !important; }
[data-testid="stImage"] img { border-radius: 16px; border: 1px solid var(--border); }
"""

st.markdown(f"<style>:root{{{_vars}}}\n{STATIC_CSS}</style>", unsafe_allow_html=True)

# ---------------------------- UI helpers --------------------
def H(markup: str) -> str:
    """Collapse HTML to one line so Markdown never treats it as a code block."""
    return "".join(line.strip() for line in markup.splitlines())


ICON_PYTHON = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2.5" y="2.5" width="12" height="12" rx="4" fill="#3B82C4"/><rect x="9.5" y="9.5" width="12" height="12" rx="4" fill="#FFD43B"/><circle cx="6.5" cy="6.5" r="1.1" fill="#fff"/><circle cx="17.5" cy="17.5" r="1.1" fill="#7A5F00"/></svg>'
ICON_STREAMLIT = '<svg viewBox="0 0 24 24" aria-hidden="true"><polygon points="12,3 22,8 12,13 2,8" fill="#FF4B4B"/><polygon points="2,11.5 12,16.5 22,11.5 22,14.5 12,19.5 2,14.5" fill="#C23B3F"/></svg>'
ICON_GROQ = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect width="24" height="24" rx="7" fill="#F55036"/><text x="12" y="17.5" text-anchor="middle" font-size="15" font-weight="800" fill="#fff" font-family="Inter,Arial,sans-serif">G</text></svg>'
ICON_QWEN = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect width="24" height="24" rx="7" fill="#615CED"/><text x="12" y="17.5" text-anchor="middle" font-size="15" font-weight="800" fill="#fff" font-family="Inter,Arial,sans-serif">Q</text></svg>'
ICON_GPT = '<svg viewBox="0 0 24 24" aria-hidden="true"><polygon points="12,1.5 21.5,7 21.5,17 12,22.5 2.5,17 2.5,7" fill="#10A37F"/><polygon points="12,7 16.5,9.5 16.5,14.5 12,17 7.5,14.5 7.5,9.5" fill="none" stroke="#fff" stroke-width="1.8"/></svg>'
ICON_VISION = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect width="24" height="24" rx="7" fill="#0EA5E9"/><path d="M3.5 12c2.2-3.6 5-5.4 8.5-5.4s6.3 1.8 8.5 5.4c-2.2 3.6-5 5.4-8.5 5.4S5.7 15.6 3.5 12z" fill="none" stroke="#fff" stroke-width="1.6"/><circle cx="12" cy="12" r="2.4" fill="#fff"/></svg>'

TECH_STACK = [
    (ICON_PYTHON, "Python"),
    (ICON_STREAMLIT, "Streamlit"),
    (ICON_GROQ, "Groq Cloud"),
    (ICON_QWEN, "Qwen Vision"),
    (ICON_GPT, "GPT-OSS"),
    (ICON_VISION, "Computer Vision"),
]


def tech_chips(css_class: str) -> str:
    chips = "".join(f'<span class="tech">{icon}<span>{html.escape(name)}</span></span>' for icon, name in TECH_STACK)
    return f'<div class="{css_class}">{chips}</div>'


def esc(value: Any) -> str:
    return html.escape(str(value))


def to_items(value: Any) -> List[str]:
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return [str(v) for v in value if str(v).strip()]
    if isinstance(value, dict):
        return [f"{k}: {v}" for k, v in value.items()]
    return [str(value)]


def bullets_html(items: List[str]) -> str:
    return "<ul>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"


# ---------------------------- Helpers -----------------------
def get_setting(name: str, default: str = "") -> str:
    """Read Streamlit secrets first, then environment variables."""
    try:
        value = st.secrets.get(name, None)
    except Exception:
        value = None
    return str(value or os.getenv(name, default) or default).strip()


def get_api_key() -> str:
    return get_setting("GROQ_API_KEY")


@st.cache_resource(show_spinner=False)
def _build_client(key: str) -> Groq:
    # Short timeout and no automatic retries, so the app never hangs for minutes.
    return Groq(api_key=key, timeout=45.0, max_retries=0)


def get_client() -> Groq:
    key = get_api_key()
    if not key:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Add it to .streamlit/secrets.toml "
            "or Streamlit Cloud → App settings → Secrets."
        )
    return _build_client(key)


def image_to_data_url(uploaded_file, max_side: int = 1024) -> str:
    """Validate, orient, resize and JPEG-encode an uploaded image."""
    image = Image.open(uploaded_file)
    image = ImageOps.exif_transpose(image).convert("RGB")
    image.thumbnail((max_side, max_side))
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=80)
    encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{encoded}"


def safe_json_loads(raw: str) -> Dict[str, Any]:
    """Parse model JSON, including JSON wrapped in Markdown fences."""
    cleaned = (raw or "").strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()
    try:
        value = json.loads(cleaned)
        return value if isinstance(value, dict) else {"summary": raw}
    except Exception:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start >= 0 and end > start:
            try:
                value = json.loads(cleaned[start:end + 1])
                return value if isinstance(value, dict) else {"summary": raw}
            except Exception:
                pass
    return {"summary": raw}


def as_text(value: Any, fallback: str = "Not clearly determined from the image.") -> str:
    if value is None or value == "":
        return fallback
    if isinstance(value, list):
        return "\n".join(f"• {item}" for item in value)
    if isinstance(value, dict):
        return "\n".join(f"**{k}:** {v}" for k, v in value.items())
    return str(value)


def _max_tokens(name: str, default: int) -> int:
    try:
        return max(200, int(get_setting(name, str(default))))
    except (TypeError, ValueError):
        return default


def run_crop_analysis(image_data_url: str, language: str, crop_hint: str, location: str) -> Dict[str, Any]:
    client = get_client()
    vision_model = get_setting("GROQ_VISION_MODEL", DEFAULT_VISION_MODEL)

    language_instruction = {
        "English": "Write the complete response in clear, simple English.",
        "اردو": "جواب آسان اور واضح اردو میں دیں۔",
        "Roman Urdu": "Jawab asaan aur wazeh Roman Urdu mein dein.",
    }.get(language, "Write in simple English.")

    prompt = f"""
You are CropSaathi AI, a cautious crop-health screening assistant for farmers,
especially smallholder farmers in Pakistan.

{language_instruction}
Possible crop supplied by user: {crop_hint or "Not specified"}.
Location supplied by user: {location or "Not specified"}.

Inspect the uploaded plant/leaf image. Do not claim certainty when the image is
unclear. This is a preliminary visual screening, not a laboratory diagnosis.
Consider disease, pest, nutrient deficiency, water stress, heat, spray injury,
and normal ageing as possible explanations.

Return ONLY a valid JSON object with these keys:
{{
 "crop": "likely crop or Unknown",
 "issue": "most likely issue or No clear issue",
 "observations": ["visible evidence only"],
 "possible_causes": ["ranked possibilities, with uncertainty"],
 "confidence_level": "Low, Medium, or High (qualitative only)",
 "immediate_steps": ["safe practical steps"],
 "management_options": ["integrated crop management options; no unsupported chemical dose"],
 "prevention": ["preventive practices"],
 "safety": ["handling and food safety precautions"],
 "when_to_seek_help": "when and where to consult an agriculture officer",
 "image_quality": "brief comment on image clarity",
 "limitations": "what cannot be confirmed from this image"
}}

Keep the answer SHORT: at most 3 items per list, each item under 20 words,
and every text field under 30 words.

Important safeguards:
- Never invent a pesticide brand, exact pesticide dose, or spray schedule.
- Do not recommend mixing chemicals.
- Prefer non-chemical and integrated pest management steps first.
- If recommending any pesticide category, tell the user to follow the locally
  registered product label and consult a qualified local agriculture officer.
- Do not state a numeric probability or calibrated confidence percentage.
- If the image does not show enough detail, clearly say so and request a closer,
  well-lit photo of both leaf surfaces and the whole plant.
"""

    response = client.chat.completions.create(
        model=vision_model,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": image_data_url}},
                ],
            }
        ],
        temperature=0.2,
        max_completion_tokens=_max_tokens("GROQ_VISION_MAX_TOKENS", DEFAULT_VISION_MAX_TOKENS),
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content or "{}"
    result = safe_json_loads(raw)
    result["_model"] = vision_model
    return result


def run_farmer_chat(question: str, language: str, assessment: Dict[str, Any] | None) -> str:
    client = get_client()
    chat_model = get_setting("GROQ_CHAT_MODEL", DEFAULT_CHAT_MODEL)

    language_instruction = {
        "English": "Answer in simple, practical English.",
        "اردو": "آسان اور عملی اردو میں جواب دیں۔",
        "Roman Urdu": "Asaan aur amli Roman Urdu mein jawab dein.",
    }.get(language, "Answer in simple English.")

    context = ""
    if assessment:
        compact = {k: v for k, v in assessment.items() if not k.startswith("_")}
        context = "\nCurrent crop image assessment (preliminary):\n" + json.dumps(
            compact, ensure_ascii=False
        )[:7000]

    system_prompt = f"""
You are CropSaathi AI, a friendly agricultural information assistant for farmers.
{language_instruction}
Give practical, clearly structured and cautious guidance suitable for Pakistan.
Ask for crop, location, crop stage, symptoms and duration if essential details are missing.
Do not pretend to be a local agriculture officer or laboratory.
Do not invent pesticide brands, application rates, or registration status.
Never advise mixing pesticides. For chemical use, direct the farmer to the
locally registered product label and a qualified agriculture extension officer.
Distinguish likely causes from confirmed diagnosis.
Keep answers brief (under 150 words) unless the farmer asks for more detail.
{context}
"""
    history = st.session_state.get("chat_history", [])[-8:]
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history)
    messages.append({"role": "user", "content": question})

    response = client.chat.completions.create(
        model=chat_model,
        messages=messages,
        max_completion_tokens=_max_tokens("GROQ_CHAT_MAX_TOKENS", DEFAULT_CHAT_MAX_TOKENS),
    )
    return response.choices[0].message.content or "Sorry, I could not generate a response."




def render_assessment(data: Dict[str, Any]) -> None:
    st.markdown('<div class="sec-title">🌿 Crop health screening</div>', unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            H(f'<div class="card"><div class="label">Likely crop</div><div class="value">{esc(as_text(data.get("crop")))}</div></div>'),
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            H(f'<div class="card"><div class="label">Possible issue</div><div class="value">{esc(as_text(data.get("issue")))}</div></div>'),
            unsafe_allow_html=True,
        )

    st.markdown(
        H(
            '<div class="note"><b>Preliminary visual screening only.</b> A photo cannot confirm a diagnosis '
            "or replace local field inspection.</div>"
        ),
        unsafe_allow_html=True,
    )

    sections = [
        ("👁️ What is visible", "observations"),
        ("🧬 Possible causes", "possible_causes"),
        ("✅ Safe immediate steps", "immediate_steps"),
        ("🛠️ Management options", "management_options"),
        ("🛡️ Prevention", "prevention"),
        ("⚠️ Safety precautions", "safety"),
    ]
    available = [(h, to_items(data.get(k))) for h, k in sections if to_items(data.get(k))]
    for i in range(0, len(available), 2):
        cols = st.columns(2)
        for col, (heading, items) in zip(cols, available[i:i + 2]):
            with col:
                st.markdown(
                    H(f'<div class="card"><h3>{esc(heading)}</h3>{bullets_html(items)}</div>'),
                    unsafe_allow_html=True,
                )

    rows = [
        ("Qualitative confidence", as_text(data.get("confidence_level"), "Low")),
        ("When to seek local help", as_text(data.get("when_to_seek_help"))),
        ("Image quality", as_text(data.get("image_quality"))),
        ("Limitations", as_text(data.get("limitations"))),
    ]
    kv = "".join(f'<div class="kv"><b>{esc(k)}</b><span>{esc(v)}</span></div>' for k, v in rows)
    st.markdown(H(f'<div class="card"><h3>📋 Summary notes</h3>{kv}</div>'), unsafe_allow_html=True)
    st.caption("Model used: " + str(data.get("_model", DEFAULT_VISION_MODEL)))


# ---------------------------- Header ------------------------
HERO_ART = H(
    """
    <svg class="hero-art" width="190" height="190" viewBox="0 0 200 200" aria-hidden="true">
      <defs>
        <linearGradient id="lf" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#B9FFD9"/><stop offset="1" stop-color="#2FD68A"/>
        </linearGradient>
      </defs>
      <circle cx="100" cy="100" r="92" fill="rgba(255,255,255,.08)" stroke="rgba(255,255,255,.28)"/>
      <path d="M100 160 C 52 140 44 84 100 38 C 156 84 148 140 100 160 Z" fill="url(#lf)"/>
      <path d="M100 150 L100 62 M100 120 L76 98 M100 104 L126 82 M100 134 L80 118" stroke="#0B6A42" stroke-width="4" stroke-linecap="round" fill="none"/>
      <circle cx="150" cy="150" r="22" fill="#0B3D28" stroke="#A5F5CC" stroke-width="2.5"/>
      <circle cx="150" cy="150" r="8" fill="none" stroke="#A5F5CC" stroke-width="3"/>
      <path d="M166 166 L178 178" stroke="#A5F5CC" stroke-width="4" stroke-linecap="round"/>
    </svg>
    """
)
st.markdown(
    H(
        f"""
        <div class="hero">
          {HERO_ART}
          <div class="eyebrow">AI CROP DOCTOR • SMART FARMING</div>
          <h1>🌱 CropSaathi AI</h1>
          <p>Upload a leaf photo, understand possible issues in seconds, and get safer,
          practical next steps in English, اردو or Roman Urdu.</p>
          {tech_chips("tech-row")}
        </div>
        """
    ),
    unsafe_allow_html=True,
)

# ---------------------------- Sidebar -----------------------
with st.sidebar:
    st.markdown('<div class="sec-title" style="font-size:1.35rem">🌾 CropSaathi</div>', unsafe_allow_html=True)
    st.markdown('<span class="pill">Farmer support assistant</span>', unsafe_allow_html=True)
    st.write("")
    st.radio("Appearance", ["Dark", "Light"], horizontal=True, key="theme_mode")
    language = st.selectbox("Response language", ["English", "اردو", "Roman Urdu"])
    st.divider()
    st.markdown("**AI models**")
    st.caption(f"Vision: {get_setting('GROQ_VISION_MODEL', DEFAULT_VISION_MODEL)}")
    st.caption(f"Chat: {get_setting('GROQ_CHAT_MODEL', DEFAULT_CHAT_MODEL)}")
    st.divider()
    st.markdown("**Quick tips**")
    st.write("• Photograph leaves in daylight.")
    st.write("• Include both healthy and affected leaves.")
    st.write("• Avoid blurry or distant photos.")
    st.write("• Share your district and crop stage for better guidance.")
    st.divider()
    if st.button("🧹 Clear chat", use_container_width=True):
        st.session_state.chat_history = []
        st.rerun()

if "assessment" not in st.session_state:
    st.session_state.assessment = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# ---------------------------- Main tabs ---------------------
tab_scan, tab_chat, tab_guide = st.tabs(["📷 Scan a crop", "💬 Ask CropSaathi", "📘 How to use"])

with tab_scan:
    st.markdown('<div class="sec-title">Check a crop leaf</div>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sec-sub">Upload a clear photo. CropSaathi identifies visible symptoms and suggests cautious next steps.</p>',
        unsafe_allow_html=True,
    )
    left, right = st.columns([1.05, 0.95], gap="large")

    with left:
        uploaded = st.file_uploader(
            "Upload crop or leaf photograph",
            type=["jpg", "jpeg", "png"],
            help="JPG or PNG. Keep the image below 8 MB for a smoother upload.",
        )
        crop_hint = st.text_input("Crop name (optional)", placeholder="e.g. cotton, wheat, tomato, mango")
        location = st.text_input("Your location (optional)", placeholder="e.g. Hyderabad, Sindh")
        if uploaded is not None:
            if uploaded.size > 8 * 1024 * 1024:
                st.error("This image is larger than 8 MB. Please resize it and upload again.")
                uploaded = None
            else:
                try:
                    preview = ImageOps.exif_transpose(Image.open(uploaded)).convert("RGB")
                    preview.thumbnail((900, 900))
                    st.image(preview, caption="Uploaded crop photograph", use_container_width=True)
                    uploaded.seek(0)
                except Exception:
                    st.error("The uploaded file is not a valid image. Please try another JPG or PNG.")

        analyse = st.button(
            "🔍 Analyse crop image", type="primary", use_container_width=True, disabled=(uploaded is None)
        )

    with right:
        steps = [
            ("1", "Upload", "Add a clear, well-lit photo of the affected leaf."),
            ("2", "Analyse", "The AI looks for visible symptoms and likely causes."),
            ("3", "Act safely", "Get cautious steps and know when to call an agriculture officer."),
        ]
        steps_html = "".join(
            f'<div class="step"><div class="num">{n}</div><div><b>{esc(t)}</b><span>{esc(d)}</span></div></div>'
            for n, t, d in steps
        )
        st.markdown(
            H(
                f"""
                <div class="card">
                  <div class="label">How it works</div>
                  <h3>Practical crop guidance in three steps</h3>
                  {steps_html}
                </div>
                <div class="note"><b>Important:</b> AI screening is not a confirmed diagnosis. A local
                agriculture officer can inspect the crop and advise on locally registered treatments.</div>
                """
            ),
            unsafe_allow_html=True,
        )

    if analyse and uploaded is not None:
        try:
            with st.spinner("CropSaathi is examining the image..."):
                uploaded.seek(0)
                image_data_url = image_to_data_url(uploaded)
                result = run_crop_analysis(image_data_url, language, crop_hint, location)
                st.session_state.assessment = result
            st.success("Image screening completed.")
        except Exception as exc:
            st.error("Crop analysis could not be completed.")
            msg = str(exc)
            if "429" in msg or "rate_limit" in msg:
                st.warning("Groq rate limit reached. Please wait about a minute and try again.")
            elif "timed out" in msg.lower() or "timeout" in msg.lower():
                st.warning("The AI model took too long to respond. Please try again.")
            st.code(msg)
            st.caption(
                "Check that your Groq API key is valid, both model IDs are available "
                "to your account, and your internet connection is working."
            )

    if st.session_state.assessment:
        render_assessment(st.session_state.assessment)

with tab_chat:
    st.markdown('<div class="sec-title">Ask an agriculture question</div>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sec-sub">Ask about crop care, symptoms, irrigation, soil health, pests, or safe farm practices.</p>',
        unsafe_allow_html=True,
    )
    if st.session_state.assessment:
        st.success("Your latest crop image screening is available as context for this chat.")

    if not st.session_state.chat_history:
        st.markdown(
            H(
                """
                <div class="card"><div class="label">Try asking</div>
                <ul>
                  <li>My cotton leaves are curling upward. What could be the reason?</li>
                  <li>How can I reduce water stress in wheat during a heat wave?</li>
                  <li>What safe steps can I take before using any pesticide?</li>
                </ul></div>
                """
            ),
            unsafe_allow_html=True,
        )

    for item in st.session_state.chat_history:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])

    question = st.chat_input("Type your question here...")
    if question:
        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Preparing practical guidance..."):
                try:
                    answer = run_farmer_chat(question, language, st.session_state.assessment)
                    st.markdown(answer)
                    st.session_state.chat_history.append({"role": "assistant", "content": answer})
                except Exception as exc:
                    st.error(f"Sorry, I could not answer just now. Technical detail: {exc}")
                    # Keep the user's question in history; do not store a fake assistant answer.

with tab_guide:
    st.markdown('<div class="sec-title">How to get a useful result</div>', unsafe_allow_html=True)
    g1, g2 = st.columns(2)
    with g1:
        st.markdown(
            H(
                """
                <div class="card"><h3>🚀 Quick start</h3>
                <ol>
                  <li>Select your preferred response language from the sidebar.</li>
                  <li>Open <b>Scan a crop</b> and upload a clear JPG or PNG photo.</li>
                  <li>Enter the crop name and district if known.</li>
                  <li>Select <b>Analyse crop image</b> and review the screening.</li>
                  <li>Open <b>Ask CropSaathi</b> to ask follow-up questions.</li>
                </ol></div>
                """
            ),
            unsafe_allow_html=True,
        )
    with g2:
        st.markdown(
            H(
                """
                <div class="card"><h3>📸 Photographing tips</h3>
                <ul>
                  <li>Take the picture in natural daylight.</li>
                  <li>Focus closely on the affected leaf.</li>
                  <li>Include the underside of the leaf if pests are suspected.</li>
                  <li>Upload separate photos of the whole plant and affected area if possible.</li>
                </ul></div>
                """
            ),
            unsafe_allow_html=True,
        )
    st.markdown(
        H(
            """
            <div class="card"><h3>🤝 Responsible use</h3>
            <p>CropSaathi AI provides preliminary information, not a laboratory diagnosis.
            Do not apply pesticides based only on an AI response. Follow the locally registered
            product label and consult a qualified agriculture extension officer before chemical treatment.</p></div>
            """
        ),
        unsafe_allow_html=True,
    )

st.markdown('<div class="footer-note">Built with</div>', unsafe_allow_html=True)
st.markdown(tech_chips("tech-foot"), unsafe_allow_html=True)
st.markdown(
    '<div class="footer-note">CropSaathi AI • Built to support informed, safer farming decisions • '
    "AI-generated guidance should be verified locally.</div>",
    unsafe_allow_html=True,
)
