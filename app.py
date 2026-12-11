import io
import time
import requests
import speech_recognition as sr
import streamlit as st
from gtts import gTTS
from pypdf import PdfReader

st.set_page_config(
    page_title="AI Interview Trainer Studio",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Supported Languages (Indian Accent + Regional & Global Languages) ---
LANGUAGE_CONFIG = {
    "English (Indian Accent)": {
        "stt": "en-IN",
        "tts_lang": "en",
        "tts_tld": "co.in",
        "instruction": "Respond clearly in English.",
    },
    "Hindi (हिंदी)": {
        "stt": "hi-IN",
        "tts_lang": "hi",
        "tts_tld": "co.in",
        "instruction": "Respond completely in natural, professional Hindi (Devanagari script). Keep technical interview terms understandable.",
    },
    "Marathi (मराठी)": {
        "stt": "mr-IN",
        "tts_lang": "mr",
        "tts_tld": "co.in",
        "instruction": "Respond completely in natural, professional Marathi (Devanagari script). Keep technical interview terms understandable.",
    },
    "Tamil (தமிழ்)": {
        "stt": "ta-IN",
        "tts_lang": "ta",
        "tts_tld": "co.in",
        "instruction": "Respond completely in natural, professional Tamil.",
    },
    "Telugu (తెలుగు)": {
        "stt": "te-IN",
        "tts_lang": "te",
        "tts_tld": "co.in",
        "instruction": "Respond completely in natural, professional Telugu.",
    },
    "Bengali (বাংলা)": {
        "stt": "bn-IN",
        "tts_lang": "bn",
        "tts_tld": "co.in",
        "instruction": "Respond completely in natural, professional Bengali.",
    },
    "Gujarati (ગુજરાતી)": {
        "stt": "gu-IN",
        "tts_lang": "gu",
        "tts_tld": "co.in",
        "instruction": "Respond completely in natural, professional Gujarati.",
    },
    "Kannada (ಕನ್ನಡ)": {
        "stt": "kn-IN",
        "tts_lang": "kn",
        "tts_tld": "co.in",
        "instruction": "Respond completely in natural, professional Kannada.",
    },
    "Malayalam (മലയാളം)": {
        "stt": "ml-IN",
        "tts_lang": "ml",
        "tts_tld": "co.in",
        "instruction": "Respond completely in natural, professional Malayalam.",
    },
    "Punjabi (ਪੰਜਾਬੀ)": {
        "stt": "pa-IN",
        "tts_lang": "pa",
        "tts_tld": "co.in",
        "instruction": "Respond completely in natural, professional Punjabi.",
    },
    "Any Language (Auto-Match User)": {
        "stt": "en-IN",
        "tts_lang": "en",
        "tts_tld": "co.in",
        "instruction": "Detect the exact language the candidate writes or speaks in and reply in that same language.",
    },
}

# --- Custom Modern Color Palette & High-Contrast Text Styling ---
st.markdown(
    """
    <style>
    /* Main canvas & default dark text */
    .stApp {
        background: linear-gradient(180deg, #F8FAFC 0%, #EEF2FF 100%);
        color: #0F172A !important;
    }
    .stApp p,
    .stApp span,
    .stApp label,
    .stApp div,
    .stApp h1,
    .stApp h2,
    .stApp h3,
    .stApp h4,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stWidgetLabel"] label,
    [data-testid="stWidgetLabel"] p,
    [data-testid="stChatMessage"] p,
    [data-testid="stChatMessage"] span,
    [data-testid="stChatMessage"] div {
        color: #0F172A !important;
    }

    /* Keep hero banner text crisp white */
    .hero-card,
    .hero-card h1,
    .hero-card p,
    .hero-card span {
        color: #FFFFFF !important;
    }

    /* Keep dark sidebar text crisp light */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0F172A 0%, #1E1B4B 100%);
    }
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] div,
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #F8FAFC !important;
    }
    [data-testid="stSidebar"] input,
    [data-testid="stSidebar"] textarea,
    [data-testid="stSidebar"] [data-baseweb="select"] > div {
        background-color: #1E293B !important;
        color: #F8FAFC !important;
        border: 1px solid #4338CA !important;
        border-radius: 8px !important;
    }
    [data-testid="stSidebar"] [data-testid="stFileUploader"] section {
        background-color: #1E293B !important;
        border: 1px dashed #6366F1 !important;
        border-radius: 10px !important;
    }
    [data-testid="stSidebar"] button {
        background: linear-gradient(90deg, #4F46E5 0%, #6366F1 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }

    .hero-card {
        background: linear-gradient(135deg, #1E1B4B 0%, #3730A3 55%, #0D9488 100%);
        padding: 1.4rem 1.8rem;
        border-radius: 16px;
        margin-bottom: 1rem;
        box-shadow: 0 10px 25px -5px rgba(30, 27, 75, 0.25);
    }
    .hero-card h1 {
        margin: 0;
        font-size: 1.85rem;
        font-weight: 700;
    }
    .hero-card p {
        margin: 0.35rem 0 0 0;
        font-size: 0.96rem;
    }
    .badge-pill {
        display: inline-block;
        background: rgba(255, 255, 255, 0.16);
        border: 1px solid rgba(255, 255, 255, 0.3);
        padding: 0.2rem 0.7rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-right: 0.4rem;
        margin-top: 0.55rem;
    }

    .stat-box {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #4F46E5;
        border-radius: 12px;
        padding: 0.75rem 1rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    }
    .stat-label {
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #64748B !important;
        font-weight: 600;
    }
    .stat-value {
        font-size: 1.02rem;
        font-weight: 700;
        color: #1E1B4B !important;
        margin-top: 0.15rem;
    }

    .voice-panel {
        background: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-top: 4px solid #0D9488;
        border-radius: 14px;
        padding: 0.9rem 1.2rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.05);
    }

    div.stButton > button {
        border-radius: 10px;
        border: 1px solid #C7D2FE;
        background-color: #FFFFFF;
        color: #312E81 !important;
        font-weight: 600;
        transition: all 0.15s ease;
    }
    div.stButton > button:hover {
        border-color: #4F46E5;
        background-color: #EEF2FF;
        color: #1E1B4B !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Secrets Validation ---
required_secrets = ["IBM_CLOUD_API_KEY", "WXO_INSTANCE_URL", "WXO_AGENT_ID"]
missing_secrets = [k for k in required_secrets if k not in st.secrets]
if missing_secrets:
    st.error(
        f"Missing required Streamlit Secrets: {', '.join(missing_secrets)}. "
        "Add them in App Settings -> Secrets."
    )
    st.stop()

API_KEY = st.secrets["IBM_CLOUD_API_KEY"].strip()
INSTANCE_URL = st.secrets["WXO_INSTANCE_URL"].strip().rstrip("/")
AGENT_ID = st.secrets["WXO_AGENT_ID"].strip()
ENV_ID = st.secrets.get("WXO_ENV_ID", "").strip()


def extract_resume_text(uploaded_file) -> str:
    """Extract clean text from an uploaded PDF or TXT resume (trimmed for fast latency)."""
    if uploaded_file is None:
        return ""
    try:
        if uploaded_file.name.lower().endswith(".pdf"):
            reader = PdfReader(io.BytesIO(uploaded_file.getvalue()))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(pages).strip()[:2800]
        return uploaded_file.getvalue().decode("utf-8", errors="ignore").strip()[:2800]
    except Exception as exc:
        return f"[Could not parse resume file: {exc}]"


def transcribe_audio(audio_file, stt_lang_code: str) -> str:
    """Convert recorded WAV audio from st.audio_input into text in the selected language."""
    recognizer = sr.Recognizer()
    audio_file.seek(0)
    with sr.AudioFile(audio_file) as source:
        audio_data = recognizer.record(source)
    return recognizer.recognize_google(audio_data, language=stt_lang_code)


def text_to_speech_bytes(text: str, tts_lang: str, tts_tld: str) -> bytes:
    """Convert AI response into fast MP3 audio using Indian accent / selected regional language."""
    clean_text = text.replace("*", "").replace("#", "").replace("`", "").strip()
    snippet = clean_text[:450]
    last_stop = max(
        snippet.rfind(". "),
        snippet.rfind("? "),
        snippet.rfind("! "),
        snippet.rfind("। "),
    )
    if last_stop > 120:
        snippet = snippet[: last_stop + 1]

    mp3_fp = io.BytesIO()
    tts = gTTS(text=snippet or clean_text[:200], lang=tts_lang, tld=tts_tld, slow=False)
    tts.write_to_fp(mp3_fp)
    mp3_fp.seek(0)
    return mp3_fp.read()


def get_iam_token(api_key: str) -> str:
    """Exchange IBM Cloud IAM API key for a bearer token and cache in session_state."""
    now = time.time()
    if (
        "iam_token" in st.session_state
        and "iam_expires_at" in st.session_state
        and now < st.session_state["iam_expires_at"] - 120
    ):
        return st.session_state["iam_token"]

    resp = requests.post(
        "https://iam.cloud.ibm.com/identity/token",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data={
            "grant_type": "urn:ibm:params:oauth:grant-type:apikey",
            "apikey": api_key,
        },
        timeout=20,
    )
    resp.raise_for_status()
    token_data = resp.json()
    st.session_state["iam_token"] = token_data["access_token"]
    st.session_state["iam_expires_at"] = now + int(token_data.get("expires_in", 3600))
    return st.session_state["iam_token"]


def ask_interview_agent(user_message: str, full_context: str, lang_instruction: str) -> str:
    """Send a fast chat completion request to the deployed watsonx Orchestrate agent."""
    token = get_iam_token(API_KEY)
    url = f"{INSTANCE_URL}/v1/orchestrate/{AGENT_ID}/chat/completions"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if len(ENV_ID) >= 32:
        headers["X-IBM-ENVIRONMENT-ID"] = ENV_ID
    if st.session_state.get("wxo_thread_id"):
        headers["X-IBM-THREAD-ID"] = st.session_state["wxo_thread_id"]

    speed_and_lang_rule = (
        f"[Language Rule: {lang_instruction} Keep your response clear, structured, and concise "
        f"(under 130 words unless detailed code/explanation is asked).]"
    )

    if not st.session_state.get("wxo_thread_id"):
        content = f"{full_context}\n{speed_and_lang_rule}\n\nCandidate Message: {user_message}"
    else:
        content = f"{speed_and_lang_rule}\n\n{user_message}"

    payload = {
        "messages": [{"role": "user", "content": content}],
        "stream": False,
    }

    resp = requests.post(url, headers=headers, json=payload, timeout=45)
    resp.raise_for_status()
    data = resp.json()

    if data.get("thread_id"):
        st.session_state["wxo_thread_id"] = data["thread_id"]

    choices = data.get("choices", [])
    if choices and "message" in choices[0]:
        return choices[0]["message"].get("content", "No response received.")
    return str(data)


# --- Sidebar: Candidate Setup, Language & Resume ---
with st.sidebar:
    st.markdown("## 🎯 Candidate Setup")
    selected_language = st.selectbox(
        "🌐 Interview & Voice Language",
        list(LANGUAGE_CONFIG.keys()),
        index=0,
        help="Switch anytime between Indian English, Hindi, Marathi, or any other language.",
    )
    lang_settings = LANGUAGE_CONFIG[selected_language]

    target_role = st.text_input("Target Role", value="Data Analyst / Software Developer")
    experience_level = st.selectbox(
        "Experience Level",
        ["Fresher / Entry-Level", "1-3 Years", "3-5 Years", "Senior"],
    )
    interview_type = st.selectbox(
        "Interview Round",
        [
            "Full Mock Interview",
            "Technical + Coding",
            "HR & Behavioral (STAR)",
            "Resume Deep-Dive",
            "System Design & Cloud",
        ],
    )
    difficulty = st.select_slider("Difficulty Level", options=["Easy", "Medium", "Hard"], value="Medium")

    st.markdown("---")
    st.markdown("### 📄 Resume & Job Description")
    uploaded_resume = st.file_uploader(
        "Upload Resume (PDF or TXT)",
        type=["pdf", "txt"],
    )
    resume_text = extract_resume_text(uploaded_resume)
    if uploaded_resume and resume_text:
        st.success(f"Loaded: {uploaded_resume.name}")

    job_description = st.text_area(
        "Paste Job Description (Optional)",
        height=95,
        placeholder="Paste key skills or job requirements here...",
    )

    st.markdown("---")
    if st.button("🔄 Start New Interview Session", use_container_width=True):
        st.session_state["messages"] = []
        st.session_state.pop("wxo_thread_id", None)
        st.session_state.pop("last_processed_mic", None)
        st.session_state.pop("latest_ai_audio", None)
        st.rerun()

context_parts = [
    f"Target Role: {target_role}",
    f"Experience Level: {experience_level}",
    f"Interview Round: {interview_type}",
    f"Difficulty: {difficulty}",
]
if resume_text:
    context_parts.append(f"Candidate Resume:\n{resume_text}")
if job_description.strip():
    context_parts.append(f"Target Job Description:\n{job_description.strip()[:1500]}")
full_candidate_context = "\n".join(context_parts)

# --- Hero Header ---
st.markdown(
    f"""
    <div class="hero-card">
        <h1>AI Interview Trainer Studio</h1>
        <p>Multilingual Indian-accent voice & chat coaching, resume-grounded questions, and instant feedback.</p>
        <span class="badge-pill">🌐 {selected_language}</span>
        <span class="badge-pill">Role: {target_role}</span>
        <span class="badge-pill">Round: {interview_type}</span>
        <span class="badge-pill">Difficulty: {difficulty}</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- AI Ethics & Responsible AI First-Page Notice ---
with st.expander("🛡️ AI Ethics, Privacy & Responsible AI Notice", expanded=False):
    st.info(
        "**Transparency & Responsible AI:** This Interview Trainer is powered by generative AI and "
        "Retrieval-Augmented Generation (RAG) on IBM watsonx Orchestrate. Questions and feedback are "
        "generated for coaching and practice only, may occasionally contain inaccuracies, and do not "
        "represent automated hiring decisions. Please avoid uploading government IDs, passwords, or confidential records."
    )

# --- Session State Initialization ---
if "messages" not in st.session_state:
    st.session_state["messages"] = [
        {
            "role": "assistant",
            "content": (
                f"Namaste! I am ready to coach you for **{target_role}** ({experience_level} — "
                f"**{interview_type}**). Switch languages anytime in the sidebar, speak into the mic, or type below!"
            ),
        }
    ]

# --- Live Session Metrics ---
user_turns = sum(1 for m in st.session_state["messages"] if m["role"] == "user")
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown(
        f'<div class="stat-box"><div class="stat-label">Questions / Turns</div><div class="stat-value">{user_turns}</div></div>',
        unsafe_allow_html=True,
    )
with col2:
    st.markdown(
        f'<div class="stat-box"><div class="stat-label">Active Language</div><div class="stat-value">{selected_language.split(" ")[0]}</div></div>',
        unsafe_allow_html=True,
    )
with col3:
    st.markdown(
        f'<div class="stat-box"><div class="stat-label">Resume Status</div><div class="stat-value">{"Active" if resume_text else "Optional"}</div></div>',
        unsafe_allow_html=True,
    )
with col4:
    transcript_text = "\n\n".join(
        f"{m['role'].upper()}: {m['content']}" for m in st.session_state["messages"]
    )
    st.download_button(
        label="📥 Download Transcript",
        data=transcript_text,
        file_name="interview_session_transcript.txt",
        mime="text/plain",
        use_container_width=True,
    )

# --- Quick Coaching Actions ---
st.markdown("#### Quick Coaching Actions")
qa1, qa2, qa3, qa4 = st.columns(4)
quick_prompt = None
with qa1:
    if st.button("🚀 Start Mock Interview", use_container_width=True):
        quick_prompt = "Start the mock interview now with Question 1 tailored to my profile and resume."
with qa2:
    if st.button("💡 Give Me a Hint", use_container_width=True):
        quick_prompt = "Give me a short hint or framework to answer the last question without giving the full answer."
with qa3:
    if st.button("📊 Score My Last Answer", use_container_width=True):
        quick_prompt = "Score my previous answer out of 10, state 2 strengths, 2 improvements, and a brief ideal answer."
with qa4:
    if st.button("⏭️ Next Question", use_container_width=True):
        quick_prompt = "Move on to the next interview question."

# --- Voice Mode Controls (Indian Accent + Multilingual Mic & AI Voice) ---
st.markdown('<div class="voice-panel">', unsafe_allow_html=True)
v_col1, v_col2, v_col3 = st.columns([1.4, 1.8, 1.3])
with v_col1:
    quick_lang = st.selectbox(
        "Quick Switch Language",
        list(LANGUAGE_CONFIG.keys()),
        index=list(LANGUAGE_CONFIG.keys()).index(selected_language),
        key="quick_lang_box",
    )
    if quick_lang != selected_language:
        lang_settings = LANGUAGE_CONFIG[quick_lang]
with v_col2:
    mic_audio = st.audio_input(f"🎤 Speak in {quick_lang.split(' ')[0]} (Click ■ when done)")
with v_col3:
    st.markdown("**🔊 AI Voice (Indian Accent)**")
    voice_enabled = st.toggle("Speak AI replies out loud", value=True)
    if st.session_state.get("latest_ai_audio") and voice_enabled:
        st.audio(st.session_state["latest_ai_audio"], format="audio/mp3", autoplay=True)
st.markdown("</div>", unsafe_allow_html=True)

voice_prompt = None
if mic_audio is not None:
    mic_bytes = mic_audio.getvalue()
    if mic_bytes and mic_bytes != st.session_state.get("last_processed_mic"):
        st.session_state["last_processed_mic"] = mic_bytes
        try:
            voice_prompt = transcribe_audio(mic_audio, lang_settings["stt"])
            st.success(f"🎙️ Heard ({quick_lang.split(' ')[0]}): *{voice_prompt}*")
        except sr.UnknownValueError:
            st.warning("Could not hear clearly. Speak closer to the mic and click ■ to stop.")
        except Exception as exc:
            st.error(f"Speech recognition error: {exc}")

st.markdown("---")

# --- Chat History Display ---
for msg in st.session_state["messages"]:
    avatar = "🎯" if msg["role"] == "assistant" else "🧑‍💻"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

# --- Handle Input from Voice, Quick Buttons, or Chat Box ---
typed_prompt = st.chat_input(f"Type or speak in {quick_lang}...")
active_prompt = voice_prompt or quick_prompt or typed_prompt

if active_prompt:
    st.session_state["messages"].append({"role": "user", "content": active_prompt})
    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown(active_prompt)

    with st.chat_message("assistant", avatar="🎯"):
        with st.spinner("Thinking..."):
            try:
                reply = ask_interview_agent(
                    active_prompt,
                    full_candidate_context,
                    lang_settings["instruction"],
                )
                if voice_enabled and reply and not reply.startswith("**API Error"):
                    try:
                        st.session_state["latest_ai_audio"] = text_to_speech_bytes(
                            reply,
                            lang_settings["tts_lang"],
                            lang_settings["tts_tld"],
                        )
                    except Exception as tts_exc:
                        st.session_state.pop("latest_ai_audio", None)
                        st.toast(f"Voice audio notice: {tts_exc}")
            except requests.HTTPError as e:
                err_text = e.response.text if e.response is not None else str(e)
                reply = f"**API Error ({e.response.status_code if e.response else 'HTTP'}):** {err_text}"
            except Exception as e:
                reply = f"**Connection Error:** {e}"
        st.markdown(reply)

    st.session_state["messages"].append({"role": "assistant", "content": reply})
    if voice_prompt or quick_prompt:
        st.rerun()
