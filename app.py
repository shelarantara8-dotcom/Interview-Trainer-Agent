import time
import requests
import streamlit as st

st.set_page_config(
    page_title="AI Interview Trainer",
    page_icon="🎯",
    layout="wide",
)

# --- AI Ethics & Transparency Notice ---
with st.expander("AI Ethics, Privacy & Usage Notice", expanded=True):
    st.info(
        "**Transparency & Responsible AI:** This Interview Trainer is powered by generative AI "
        "and Retrieval-Augmented Generation (RAG) on IBM watsonx Orchestrate. "
        "Responses are generated for practice and coaching purposes only, may occasionally "
        "contain inaccuracies, and should not be treated as official hiring decisions. "
        "Avoid entering sensitive personal data (government IDs, passwords, or confidential records)."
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


def ask_interview_agent(user_message: str, profile_context: str) -> str:
    """Send a chat completion request to the deployed watsonx Orchestrate agent."""
    token = get_iam_token(API_KEY)
    url = f"{INSTANCE_URL}/v1/orchestrate/{AGENT_ID}/chat/completions"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-IBM-ENVIRONMENT-ID": "live",
    }
    if st.session_state.get("wxo_thread_id"):
        headers["X-IBM-THREAD-ID"] = st.session_state["wxo_thread_id"]

    # Attach candidate context on the first turn of a session
    content = (
        f"[Candidate Profile: {profile_context}]\n\n{user_message}"
        if not st.session_state.get("wxo_thread_id")
        else user_message
    )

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


# --- Sidebar: Candidate Setup ---
with st.sidebar:
    st.header("Candidate Profile")
    target_role = st.text_input("Target Role", value="Software Developer / BSc IT Graduate")
    experience_level = st.selectbox(
        "Experience Level",
        ["Fresher / Entry-Level", "1-3 Years", "3-5 Years", "Senior"],
    )
    interview_type = st.selectbox(
        "Interview Focus",
        ["Technical + Coding", "HR & Behavioral (STAR)", "System Design & Cloud", "Full Mock Interview"],
    )
    difficulty = st.select_slider("Difficulty", options=["Easy", "Medium", "Hard"], value="Medium")

    if st.button("Start New Interview Session", use_container_width=True):
        st.session_state["messages"] = []
        st.session_state.pop("wxo_thread_id", None)
        st.rerun()

profile_summary = (
    f"Role={target_role}, Level={experience_level}, "
    f"Focus={interview_type}, Difficulty={difficulty}"
)

# --- Main Chat Interface ---
st.title("AI Interview Trainer")
st.caption("Practice mock interviews, get structured feedback, and refine your answers.")

if "messages" not in st.session_state:
    st.session_state["messages"] = [
        {
            "role": "assistant",
            "content": (
                f"Welcome! I'm your **Interview Trainer** configured for **{target_role}** "
                f"({experience_level} — {interview_type}). Type **Start interview** whenever you're ready!"
            ),
        }
    ]

for msg in st.session_state["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Type your answer or say 'Start interview'..."):
    st.session_state["messages"].append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Evaluating and preparing next question..."):
            try:
                reply = ask_interview_agent(prompt, profile_summary)
            except requests.HTTPError as e:
                err_text = e.response.text if e.response is not None else str(e)
                reply = f"**API Error ({e.response.status_code if e.response else 'HTTP'}):** {err_text}"
            except Exception as e:
                reply = f"**Connection Error:** {e}"
        st.markdown(reply)

    st.session_state["messages"].append({"role": "assistant", "content": reply})
