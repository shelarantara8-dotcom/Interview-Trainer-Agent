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

# --- Custom Modern Color Palette & Styling ---
st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(180deg, #F8FAFC 0%, #EEF2FF 100%);
        color: #0F172A;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0F172A 0%, #1E1B4B 100%);
    }
    [data-testid="stSidebar"] * {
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
        padding: 1.5rem 2rem;
        border-radius: 16px;
        color: #FFFFFF;
        margin-bottom: 1rem;
        box-shadow: 0 10px 25px -5px rgba(30, 27, 75, 0.25);
    }
    .hero-card h1 {
        margin: 0;
        font-size: 1.9rem;
        font-weight: 700;
        color: #FFFFFF;
    }
    .hero-card p {
        margin: 0.4rem 0 0 0;
        font-size: 0.98rem;
        color: #E0E7FF;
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
        margin-top: 0.6rem;
        color: #FFFFFF;
    }

    .stat-box {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #4F46E5;
        border-radius: 12px;
        padding: 0.8rem 1rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    }
    .stat-label {
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #64748B;
        font-weight: 600;
    }
    .stat-value {
        font-size: 1.05rem;
        font-weight: 700;
        color: #1E1B4B;
        margin-top: 0.15rem;
    }

    .voice-panel {
        background: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-top: 4px solid #0D9488;
        border-radius: 14px;
        padding: 1rem 1.2rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.05);
    }

    div.stButton > button {
        border-radius: 10px;
        border: 1px solid #C7D2FE;
        background-color: #FFFFFF;
        color: #312E81;
        font-weight: 600;
        transition: all 0.15s ease;
    }
    div.stButton > button:hover {
        border-color: #4F46E5;
        background-color: #EEF2FF;
        color: #1E1B4B;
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
    """Extract clean text from an uploaded PDF or TXT resume."""
    if uploaded_file is None:
        return ""
    try:
        if uploaded_file.name.lower().endswith(".pdf"):
            reader = PdfReader(io.BytesIO(uploaded_file.getvalue()))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(pages).strip()[:6000]
        return uploaded_file.getvalue().decode("utf-8", errors="ignore").strip()[:6000]
    except Exception as exc:
        return f"[Could not parse resume file: {exc}]"


def transcribe_audio(audio_file) -> str:
    """Convert recorded WAV audio from st.audio_input into text."""
    recognizer = sr.Recognizer()
    audio_file.seek(0)
    with sr.AudioFile(audio_file) as source:
        audio_data = recognizer.record(source)
    return recognizer.recognize_google(audio_data)


def text_to_speech_bytes(text: str) -> bytes:
    """Convert AI response text into MP3 audio bytes for st.audio."""
    clean_text = text.replace("*", "").replace("#", "").replace("`", "")[:1200]
    mp3_fp = io.BytesIO()
    tts = gTTS(text=clean_text, lang="en")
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
        timeout=30,
    )
    resp.raise_for_status()
    token_data = resp.json()
    st.session_state["iam_token"] = token_data["access_token"]
    st.session_state["iam_expires_at"] = now + int(token_data.get("expires_in", 3600))
    return st.session_state["iam_token"]


def ask_interview_agent(user_message: str, full_context: str) -> str:
    """Send a chat completion request to the deployed watsonx Orchestrate agent."""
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

    if not st.session_state.get("wxo_thread_id"):
        content = f"{full_context}\n\nCandidate Message: {user_message}"
    else:
        content = user_message

    payload = {
        "messages": [{"role": "user", "content": content}],
        "stream": False,
    }

    resp = requests.post(url, headers=headers, json=payload, timeout=90)
    resp.raise_for_status()
    data = resp.json()

    if data.get("thread_id"):
        st.session_state["wxo_thread_id"] = data["thread_id"]

    choices = data.get("choices", [])
    if choices and "message" in choices[0]:
        return choices[0]["message"].get("content", "No response received.")
    return str(data)


# --- Sidebar: Candidate Setup, Resume Upload & JD ---
with st.sidebar:
    st.markdown("## 🎯 Candidate Setup")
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
        help="Your agent will ask personalized questions based on your skills and projects.",
    )
    resume_text = extract_resume_text(uploaded_resume)
    if uploaded_resume and resume_text:
        st.success(f"Loaded: {uploaded_resume.name}")

    job_description = st.text_area(
        "Paste Job Description (Optional)",
        height=110,
        placeholder="Paste key skills or job requirements here to tailor questions...",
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
    context_parts.append(f"Target Job Description:\n{job_description.strip()[:3000]}")
full_candidate_context = "\n".join(context_parts)

# --- Hero Header ---
st.markdown(
    f"""
    <div class="hero-card">
        <h1>AI Interview Trainer Studio</h1>
        <p>Voice + chat mock interviews, resume-grounded questioning, and structured STAR & technical coaching.</p>
        <span class="badge-pill">Role: {target_role}</span>
        <span class="badge-pill">Round: {interview_type}</span>
        <span class="badge-pill">Difficulty: {difficulty}</span>
        <span class="badge-pill">{'Resume Attached ✅' if resume_text else 'No Resume Uploaded'}</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- AI Ethics & Responsible AI First-Page Notice ---
with st.expander("🛡️ AI Ethics, Privacy & Responsible AI Notice", expanded=True):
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
                f"Welcome! I am ready to coach you for **{target_role}** ({experience_level} — "
                f"**{interview_type}**, **{difficulty}** difficulty). "
                "Use the microphone above or type below to begin!"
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
        f'<div class="stat-box"><div class="stat-label">Resume Status</div><div class="stat-value">{"Active" if resume_text else "Optional"}</div></div>',
        unsafe_allow_html=True,
    )
with col3:
    st.markdown(
        f'<div class="stat-box"><div class="stat-label">JD Matching</div><div class="stat-value">{"Enabled" if job_description.strip() else "General"}</div></div>',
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
        quick_prompt = "Can you give me a structured hint or framework to answer the last question without giving away the full answer?"
with qa3:
    if st.button("📊 Score My Last Answer", use_container_width=True):
        quick_prompt = "Please score my previous answer out of 10, highlight strengths, point out gaps, and show an ideal sample response."
with qa4:
    if st.button("⏭️ Next Question", use_container_width=True):
        quick_prompt = "Move on to the next interview question and gradually increase the depth."

# --- Voice Mode Controls (Speak with Mic + AI Voice Reply) ---
st.markdown('<div class="voice-panel">', unsafe_allow_html=True)
v_col1, v_col2 = st.columns([2, 1])
with v_col1:
    mic_audio = st.audio_input("🎤 Speak Your Answer (Microphone)")
with v_col2:
    st.markdown("**🔊 AI Voice Output**")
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
            voice_prompt = transcribe_audio(mic_audio)
            st.info(f"🎙️ Transcribed speech: *{voice_prompt}*")
        except Exception as exc:
            st.warning(f"Could not transcribe audio clearly ({exc}). Please try again or type your answer.")

st.markdown("---")

# --- Chat History Display ---
for msg in st.session_state["messages"]:
    avatar = "🎯" if msg["role"] == "assistant" else "🧑‍💻"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

# --- Handle Input from Voice, Quick Buttons, or Chat Box ---
typed_prompt = st.chat_input("Type your interview answer, or ask for feedback...")
active_prompt = voice_prompt or quick_prompt or typed_prompt

if active_prompt:
    st.session_state["messages"].append({"role": "user", "content": active_prompt})
    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown(active_prompt)

    with st.chat_message("assistant", avatar="🎯"):
        with st.spinner("Analyzing your response & preparing feedback..."):
            try:
                reply = ask_interview_agent(active_prompt, full_candidate_context)
                if voice_enabled and reply and not reply.startswith("**API Error"):
                    try:
                        st.session_state["latest_ai_audio"] = text_to_speech_bytes(reply)
                    except Exception:
                        st.session_state.pop("latest_ai_audio", None)
            except requests.HTTPError as e:
                err_text = e.response.text if e.response is not None else str(e)
                reply = f"**API Error ({e.response.status_code if e.response else 'HTTP'}):** {err_text}"
            except Exception as e:
                reply = f"**Connection Error:** {e}"
        st.markdown(reply)

    st.session_state["messages"].append({"role": "assistant", "content": reply})
    if voice_prompt or quick_prompt:
        st.rerun()
