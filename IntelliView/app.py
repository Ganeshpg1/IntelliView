import html
import json
import time
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

from intelliview.cv_parser import extract_cv_text, analyze_cv
from intelliview.interview import (
    create_interview_plan,
    assess_answer,
    choose_followup,
    build_final_report,
)
from intelliview.speech import transcribe_audio
from intelliview.storage import save_session


APP_DIR = Path(__file__).resolve().parent
SAMPLE_CV_PATH = APP_DIR / "sample_data" / "sample_cv.txt"
WHISPER_MODEL = "base"  # Fixed model; no selector is shown.

load_dotenv()

st.set_page_config(
    page_title="IntelliView | AI Interview",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------- UI theme -----------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

    :root {
      --bg:#080d18;
      --surface:#111a2b;
      --surface-2:#172238;
      --surface-3:#1d2a42;
      --border:rgba(148,163,184,.18);
      --text:#edf3ff;
      --muted:#a5b2c8;
      --accent:#8b7cff;
      --accent-2:#6f63f5;
      --cyan:#55d6e8;
    }

    html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
    .stApp {
      background:
        radial-gradient(ellipse at 12% 0%,rgba(91,78,210,.20),transparent 34rem),
        radial-gradient(ellipse at 95% 10%,rgba(37,174,194,.09),transparent 28rem),
        linear-gradient(180deg,#080d18 0%,#0b1220 55%,#080d18 100%);
      color:var(--text);
    }
    [data-testid="stAppViewContainer"], [data-testid="stMain"],
    section[data-testid="stMain"] > div, .main, .block-container {
      background:transparent !important;
      color:var(--text) !important;
    }
    [data-testid="stHeader"] {background:rgba(8,13,24,.88) !important;}
    [data-testid="stToolbar"] {color:var(--text) !important;}
    .block-container {max-width:1200px;padding-top:1.7rem;padding-bottom:3rem;}

    /* Global text */
    .stApp, .stApp p, .stApp span, .stApp label, .stApp li,
    .stApp small, .stApp summary, .stApp div,
    [data-testid="stMarkdownContainer"],
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] span {
      color:var(--text);
    }
    h1,h2,h3,h4,h5,h6,
    [data-testid="stMarkdownContainer"] h1,
    [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3 {
      color:#f4f7ff !important;
      font-family:'Manrope',sans-serif !important;
      letter-spacing:-.035em;
    }
    [data-testid="stCaptionContainer"], .stCaption,
    .iv-muted {color:var(--muted) !important;}

    /* Sidebar */
    [data-testid="stSidebar"], [data-testid="stSidebar"] > div,
    [data-testid="stSidebarContent"] {
      background:#0b1322 !important;
      color:var(--text) !important;
      border-right:1px solid var(--border);
    }
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {color:var(--text) !important;}

    /* Hero */
    .iv-hero {
      position:relative;overflow:hidden;padding:32px 36px;border-radius:24px;
      color:#fff;background:linear-gradient(115deg,#171b38 0%,#302b78 54%,#5146ad 100%);
      border:1px solid rgba(171,160,255,.24);
      box-shadow:0 20px 55px rgba(0,0,0,.30);margin-bottom:12px;
    }
    .iv-hero:after {
      content:"";position:absolute;width:280px;height:280px;right:-65px;top:-145px;
      border:1px solid rgba(255,255,255,.19);border-radius:50%;
      box-shadow:0 0 0 30px rgba(255,255,255,.035),0 0 0 65px rgba(255,255,255,.025);
    }
    .iv-brand {
      display:inline-flex;padding:6px 11px;border:1px solid rgba(255,255,255,.25);
      background:rgba(255,255,255,.10);border-radius:999px;font-size:12px;
      font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#f3f0ff;
    }
    .iv-hero h1 {color:#fff !important;font-size:clamp(2rem,4vw,2.9rem);margin:15px 0 5px;line-height:1.12;}
    .iv-hero p {color:rgba(245,247,255,.86) !important;margin:0;font-size:1rem;max-width:650px;}
    .iv-eyebrow {color:#a99fff !important;font-size:.75rem;font-weight:800;letter-spacing:.12em;text-transform:uppercase;margin-bottom:5px;}

    /* Cards and question panel */
    .iv-card {
      background:linear-gradient(145deg,rgba(21,32,52,.98),rgba(15,24,41,.98));
      border:1px solid var(--border);border-radius:18px;padding:21px 23px;
      box-shadow:0 12px 32px rgba(0,0,0,.18);margin:8px 0 15px;color:var(--text);
    }
    .iv-card p, .iv-card li {color:#c4cee0 !important;}
    .iv-question {
      background:linear-gradient(135deg,#17243b 0%,#211f46 100%);
      border:1px solid rgba(139,124,255,.34);border-left:5px solid var(--accent);
      border-radius:18px;padding:23px 25px;margin:10px 0 14px;
      box-shadow:0 12px 30px rgba(0,0,0,.20);color:#f3f4ff !important;
      font-size:1.12rem;line-height:1.65;font-weight:600;
    }
    .iv-pill {
      display:inline-block;background:#292653;color:#d9d4ff !important;
      border:1px solid rgba(157,145,255,.27);padding:5px 10px;
      border-radius:999px;font-size:.76rem;font-weight:700;margin-right:6px;
    }
    .iv-step {
      background:linear-gradient(145deg,#17243a,#111c2e);
      border:1px solid var(--border);border-radius:14px;padding:14px 16px;min-height:78px;
    }
    .iv-step strong {display:block;color:#f1f5ff !important;font-size:1.05rem;}
    .iv-step span {color:var(--muted) !important;font-size:.78rem;}

    /* Inputs */
    .stTextInput input, .stTextArea textarea,
    [data-baseweb="input"] input, [data-baseweb="textarea"] textarea,
    [data-testid="stNumberInput"] input {
      background:#101b2d !important;color:#f0f4ff !important;
      -webkit-text-fill-color:#f0f4ff !important;
      border:1px solid #34435d !important;border-radius:10px !important;
      caret-color:#a99fff !important;
    }
    input::placeholder, textarea::placeholder {
      color:#8493ad !important;-webkit-text-fill-color:#8493ad !important;opacity:1 !important;
    }
    [data-baseweb="select"] > div {
      background:#101b2d !important;border-color:#34435d !important;color:#f0f4ff !important;
    }
    [data-baseweb="select"] *, [role="listbox"] *, [role="option"] {
      color:#edf3ff !important;
    }
    [data-baseweb="popover"] > div, [data-baseweb="menu"],
    [role="listbox"] {background:#17243a !important;border:1px solid #34435d !important;}
    [role="option"]:hover {background:#293956 !important;}
    [data-testid="stFileUploader"] {
      background:#111c2e !important;border:1px dashed #59658a !important;
      border-radius:14px;padding:10px;
    }
    [data-testid="stFileUploader"] section,
    [data-testid="stFileUploader"] section > div {background:transparent !important;}
    [data-testid="stFileUploader"] small,
    [data-testid="stFileUploader"] label {color:#c5cee0 !important;}

    /* Buttons */
    div.stButton > button[kind="primary"],
    .stDownloadButton > button[kind="primary"] {
      background:linear-gradient(100deg,#6759e8,#8b7cff) !important;
      color:#fff !important;border:0 !important;border-radius:11px;
      font-weight:700;min-height:2.8rem;
      box-shadow:0 7px 20px rgba(103,89,232,.25);
    }
    div.stButton > button[kind="primary"]:hover {
      background:linear-gradient(100deg,#776af4,#9b8fff) !important;
      color:#fff !important;transform:translateY(-1px);
    }
    div.stButton > button, .stDownloadButton > button {
      background:#18253a !important;color:#e8eeff !important;
      border:1px solid #3a4964 !important;border-radius:10px;font-weight:600;
    }
    div.stButton > button:hover, .stDownloadButton > button:hover {
      background:#24334e !important;border-color:#6e69bb !important;color:#fff !important;
    }
    div.stButton > button *, .stDownloadButton > button * {color:inherit !important;}

    /* Tabs, metrics, alerts, expanders, progress */
    [data-testid="stTabs"] button {
      color:#aebbd1 !important;font-weight:700;
    }
    [data-testid="stTabs"] button[aria-selected="true"] {
      color:#c9c2ff !important;border-bottom-color:#8b7cff !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab-highlight"] {background:#8b7cff !important;}
    [data-testid="stExpander"] {
      background:#111c2e !important;border:1px solid var(--border) !important;border-radius:13px;
    }
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary span {color:#e8efff !important;}
    [data-testid="stMetric"] {
      background:linear-gradient(145deg,#17243a,#111c2e) !important;
      border:1px solid var(--border) !important;padding:14px 16px;border-radius:14px;
    }
    [data-testid="stMetricLabel"], [data-testid="stMetricValue"],
    [data-testid="stMetricDelta"] {color:#edf3ff !important;}
    [data-testid="stAlert"] {
      background:#17243a !important;border:1px solid #3a4964 !important;color:#edf3ff !important;
    }
    [data-testid="stAlert"] p, [data-testid="stAlert"] span {color:#edf3ff !important;}
    [data-testid="stProgress"] > div > div {background:#283650 !important;}
    [data-testid="stProgress"] [data-testid="stProgressBar"] {background:#8b7cff !important;}
    hr {border-color:var(--border) !important;}
    .iv-footer {color:#8190aa !important;font-size:.78rem;text-align:center;padding-top:25px;}

    @media(max-width:700px) {
      .iv-hero{padding:24px 22px}
      .iv-card{padding:17px}
      .iv-question{padding:18px}
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ----------------------------- Helpers -----------------------------
def speak_question_button(question_text: str, key: str) -> None:
    """Browser text-to-speech; audio is generated locally by the browser."""
    safe_text = json.dumps(question_text, ensure_ascii=False)
    safe_key = html.escape(key)
    components.html(
        f"""
        <div style="font-family:Arial,sans-serif;padding:2px 0 5px">
          <button id="speak-{safe_key}" type="button"
            style="display:inline-flex;align-items:center;gap:9px;padding:10px 16px;
            border:1px solid #d9d7ff;border-radius:11px;background:#f2f1ff;
            color:#5148c9;font-size:14px;font-weight:700;cursor:pointer;">
            <span style="font-size:17px">🔊</span><span>Speak question aloud</span>
          </button>
          <span id="status-{safe_key}" style="font-size:12px;color:#a5b2c8;margin-left:9px"></span>
        </div>
        <script>
          const questionText = {safe_text};
          const btn = document.getElementById("speak-{safe_key}");
          const status = document.getElementById("status-{safe_key}");
          btn.addEventListener("click", () => {{
            if (!("speechSynthesis" in window)) {{
              status.textContent = "Speech is not supported in this browser.";
              return;
            }}
            window.speechSynthesis.cancel();
            const utterance = new SpeechSynthesisUtterance(questionText);
            utterance.lang = "en-IN";
            utterance.rate = 0.92;
            utterance.pitch = 1;
            utterance.onstart = () => status.textContent = "Speaking…";
            utterance.onend = () => status.textContent = "";
            utterance.onerror = () => status.textContent = "Could not play speech.";
            window.speechSynthesis.speak(utterance);
          }});
        </script>
        """,
        height=54,
    )


def reset_interview():
    st.session_state.cv_profile = None
    st.session_state.plan = None
    st.session_state.answers = []
    st.session_state.question_index = 0
    st.session_state.current_question = None
    st.session_state.done = False
    st.session_state.session_started = None
    st.session_state.session_id = None
    st.session_state.followup_count = 0
    st.session_state.final_report = None
    st.session_state.interview_generation += 1


def as_list(value):
    return value if isinstance(value, list) else []


# ----------------------------- Session state -----------------------------
DEFAULTS = {
    "cv_text": "",
    "cv_profile": None,
    "plan": None,
    "answers": [],
    "question_index": 0,
    "current_question": None,
    "done": False,
    "session_started": None,
    "session_id": None,
    "followup_count": 0,
    "final_report": None,
    "interview_generation": 0,
}
for state_key, default in DEFAULTS.items():
    if state_key not in st.session_state:
        st.session_state[state_key] = default


# ----------------------------- Header -----------------------------
st.markdown(
    """
    <div class="iv-hero">
      <div class="iv-brand">✦ AI-powered interview practice</div>
      <h1>IntelliView</h1>
      <p>Your CV becomes the starting point for a focused, adaptive technical
      interview in Python and Machine Learning.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
st.caption("A learning and research prototype. Feedback is decision support, not a hiring decision.")


# ----------------------------- Minimal sidebar -----------------------------
with st.sidebar:
    st.markdown("## ⚙️ Interview setup")
    st.caption("Configure your practice session.")
    candidate_name = st.text_input(
        "Candidate name", value="Candidate",
        help="Optional. Used only in the saved report.",
    )
    role = st.selectbox(
        "Target role",
        [
            "Junior Python & Machine Learning Engineer",
            "Python Developer",
            "Junior ML Engineer",
        ],
    )
    difficulty = st.selectbox(
        "Difficulty level",
        ["Beginner", "Intermediate", "Advanced"],
        index=1,
    )
    max_questions = st.selectbox(
        "Number of main questions", [3, 4, 5], index=1
    )
    st.markdown("---")
    st.caption("Speech recognition uses the Whisper **base** model automatically.")


tab_interview, tab_report, tab_about = st.tabs(
    ["🎯  Interview", "📊  Feedback report", "ℹ️  About"]
)


# ============================================================
# Interview tab
# ============================================================
with tab_interview:
    st.markdown('<div class="iv-eyebrow">Step 1 · Get started</div>', unsafe_allow_html=True)
    st.markdown("## Prepare your interview")
    st.markdown(
        '<p class="iv-muted">Upload your CV and IntelliView will identify relevant '
        'skills and projects to build your interview.</p>',
        unsafe_allow_html=True,
    )

    upload_col, sample_col = st.columns([3, 1])
    with upload_col:
        uploaded_file = st.file_uploader(
            "Choose your CV", type=["pdf", "txt"],
            help="Supported formats: PDF and TXT.",
            label_visibility="collapsed",
        )
    with sample_col:
        if st.button("Use sample CV", use_container_width=True):
            try:
                if not SAMPLE_CV_PATH.exists():
                    raise FileNotFoundError(f"Sample CV not found: {SAMPLE_CV_PATH}")
                st.session_state.cv_text = SAMPLE_CV_PATH.read_text(encoding="utf-8")
                st.success("Sample CV loaded.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not load sample CV: {exc}")

    if uploaded_file is not None:
        try:
            raw = uploaded_file.getvalue()
            if uploaded_file.name.lower().endswith(".pdf"):
                extracted = extract_cv_text(raw, ".pdf")
            else:
                extracted = raw.decode("utf-8", errors="replace")
            if extracted.strip():
                if extracted != st.session_state.cv_text:
                    st.session_state.cv_text = extracted
                st.success(f"CV ready · {len(extracted):,} characters extracted")
            else:
                st.warning("No readable text was found. A scanned PDF may need OCR.")
        except Exception as exc:
            st.error(f"Could not read the uploaded CV: {exc}")

    if st.session_state.cv_text:
        with st.expander("Preview CV text"):
            st.text(st.session_state.cv_text[:6000])

        if st.button(
            "✨  Analyze CV & create interview",
            type="primary",
            use_container_width=True,
            disabled=not bool(st.session_state.cv_text.strip()),
        ):
            try:
                with st.spinner("Analyzing your CV and preparing personalized questions..."):
                    profile = analyze_cv(st.session_state.cv_text)
                    plan = create_interview_plan(profile, role, difficulty, max_questions)

                questions = plan.get("questions", [])
                if not questions:
                    raise ValueError("No interview questions were generated.")

                st.session_state.cv_profile = profile
                st.session_state.plan = plan
                st.session_state.answers = []
                st.session_state.question_index = 0
                st.session_state.current_question = questions[0]
                st.session_state.done = False
                st.session_state.session_started = time.time()
                st.session_state.session_id = f"iv-{int(time.time())}"
                st.session_state.followup_count = 0
                st.session_state.final_report = None
                st.session_state.interview_generation += 1
                st.success("Your personalized interview is ready.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not prepare the interview: {exc}")
                st.info("Check that Ollama is running and the model configured in .env is available.")

    if st.session_state.cv_profile:
        with st.expander("View extracted CV profile"):
            st.json(st.session_state.cv_profile)

    # ------------------------- Active interview -------------------------
    if st.session_state.plan and not st.session_state.done:
        question = st.session_state.current_question
        if question is None:
            st.error("The current question is missing. Please restart the interview.")
        else:
            q_index = st.session_state.question_index
            followup_count = st.session_state.followup_count
            generation = st.session_state.interview_generation
            total_main = len(st.session_state.plan["questions"])
            is_followup = question.get("type") == "adaptive_followup"

            st.markdown("---")
            if is_followup:
                st.markdown('<div class="iv-eyebrow">Personalized follow-up</div>', unsafe_allow_html=True)
                st.markdown("## Let's explore your answer further")
            else:
                st.markdown('<div class="iv-eyebrow">Step 2 · Interview in progress</div>', unsafe_allow_html=True)
                st.markdown(f"## Question {q_index + 1} of {total_main}")
                st.progress(
                    min(q_index / max(total_main, 1), 1.0),
                    text=f"{q_index} of {total_main} main questions completed",
                )

            focus = str(question.get("focus", "Technical understanding"))
            question_text = str(question.get("question", ""))
            pill_type = "Follow-up" if is_followup else "Core question"
            st.markdown(
                f'<span class="iv-pill">{html.escape(focus)}</span>'
                f'<span class="iv-pill">{pill_type}</span>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<div class="iv-question">{html.escape(question_text)}</div>',
                unsafe_allow_html=True,
            )

            # Browser speech synthesis: no external TTS API is required.
            speak_question_button(
                question_text,
                f"q_{generation}_{q_index}_{followup_count}",
            )

            st.markdown("### Your response")
            st.markdown(
                '<p class="iv-muted">Type your answer or record it. '
                'You can review and correct the transcript before submitting.</p>',
                unsafe_allow_html=True,
            )

            suffix = f"{generation}_{q_index}_{followup_count}"
            answer_key = f"answer_{suffix}"
            audio_key = f"audio_{suffix}"
            transcribe_key = f"transcribe_{suffix}"
            transcript_key = f"transcript_{suffix}"
            review_key = f"review_{suffix}"

            answer_text = st.text_area(
                "Type your answer here",
                key=answer_key,
                height=150,
                placeholder="Explain your approach, reasoning and relevant examples...",
            )

            st.markdown("**Or use your microphone**")
            audio = st.audio_input("Record your answer", key=audio_key)

            if audio is not None and st.button(
                "🎧  Transcribe recording", key=transcribe_key
            ):
                try:
                    with st.spinner("Transcribing with Whisper base..."):
                        transcript_text = transcribe_audio(
                            audio.getvalue(), WHISPER_MODEL
                        )
                    st.session_state[transcript_key] = transcript_text
                    st.session_state[review_key] = transcript_text
                    st.rerun()
                except Exception as exc:
                    st.error(f"Transcription failed: {exc}")

            transcript_text = st.session_state.get(transcript_key, "")
            if transcript_text:
                st.success("Transcript ready — review it before submitting.")
                if review_key not in st.session_state:
                    st.session_state[review_key] = transcript_text
                st.text_area(
                    "Review and edit transcript",
                    key=review_key,
                    height=120,
                )
                reviewed_transcript = st.session_state.get(review_key, transcript_text)
            else:
                reviewed_transcript = ""

            final_answer = (
                reviewed_transcript.strip()
                if reviewed_transcript.strip()
                else answer_text.strip()
            )
            answer_source = "Whisper transcript" if reviewed_transcript.strip() else "Typed answer"

            submit_col, hint_col = st.columns([1, 2])
            with submit_col:
                submit_clicked = st.button(
                    "Submit answer  →",
                    type="primary",
                    use_container_width=True,
                    disabled=not bool(final_answer),
                    key=f"submit_{suffix}",
                )
            with hint_col:
                st.markdown(
                    '<p class="iv-muted" style="padding-top:10px;">Your answer is '
                    'assessed against the question and its rubric.</p>',
                    unsafe_allow_html=True,
                )

            if submit_clicked:
                try:
                    with st.spinner("Step 1/2 · Evaluating your answer..."):
                        assessment = assess_answer(
                            question, final_answer, st.session_state.cv_profile
                        )

                    entry = {
                        "question": question,
                        "answer": final_answer,
                        "assessment": assessment,
                        "answer_source": answer_source,
                    }

                    should_follow = (
                        not is_followup
                        and q_index == 0
                        and followup_count == 0
                        and q_index < total_main - 1
                    )
                    follow = None
                    if should_follow:
                        with st.spinner("Step 2/2 · Creating an adaptive follow-up..."):
                            follow = choose_followup(
                                question,
                                final_answer,
                                assessment,
                                st.session_state.cv_profile,
                            )

                    # Append only after required LLM calls succeed.
                    st.session_state.answers.append(entry)
                    st.session_state.final_report = None

                    if follow and str(follow.get("question", "")).strip():
                        follow_text = str(follow["question"]).strip()
                        entry["followup_question"] = follow_text
                        entry["followup_reason"] = follow.get("reason", "")
                        st.session_state.current_question = {
                            "question": follow_text,
                            "focus": "Clarify or deepen the previous answer",
                            "type": "adaptive_followup",
                            "rubric_points": as_list(follow.get("rubric_points", [])),
                        }
                        st.session_state.followup_count += 1
                        st.rerun()

                    st.session_state.question_index += 1
                    if st.session_state.question_index >= total_main:
                        st.session_state.done = True
                        st.session_state.current_question = None
                    else:
                        st.session_state.current_question = (
                            st.session_state.plan["questions"][
                                st.session_state.question_index
                            ]
                        )
                    st.rerun()

                except Exception as exc:
                    st.error(f"Could not process your answer: {exc}")
                    st.info(
                        "Your answer was not saved if assessment or follow-up generation failed. "
                        "Check the Streamlit terminal for details."
                    )

    elif st.session_state.done:
        st.markdown("---")
        st.markdown(
            """
            <div class="iv-card">
              <div class="iv-eyebrow">Interview complete</div>
              <h2>Great work — you've completed the interview.</h2>
              <p class="iv-muted">Your structured feedback is available in the Feedback report tab.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Start a new interview", type="primary"):
            reset_interview()
            st.rerun()


# ============================================================
# Feedback report tab
# ============================================================
with tab_report:
    st.markdown('<div class="iv-eyebrow">Your performance</div>', unsafe_allow_html=True)
    st.markdown("## Interview feedback")

    if not st.session_state.answers:
        st.info("Your feedback report will appear here after you submit interview answers.")
    else:
        # Cache the report so ordinary Streamlit reruns don't call the LLM again.
        if st.session_state.final_report is None:
            try:
                with st.spinner("Preparing your evidence-based feedback..."):
                    st.session_state.final_report = build_final_report(
                        st.session_state.answers,
                        st.session_state.cv_profile or {},
                    )
            except Exception as exc:
                st.error(f"Report generation failed: {exc}")

        report = st.session_state.final_report
        if report is not None:
            scores = report.get("dimension_scores", {})
            dimensions = [
                "technical_correctness", "relevance", "completeness",
                "clarity", "organization",
            ]
            metric_cols = st.columns(5)
            for col, dimension in zip(metric_cols, dimensions):
                value = scores.get(dimension)
                if value is not None:
                    col.metric(dimension.replace("_", " ").title(), f"{float(value):.1f}/5")

            overall = float(report.get("overall_score", 0))
            st.markdown(
                f"""
                <div class="iv-card">
                  <div class="iv-eyebrow">Weighted result</div>
                  <div style="font-family:Manrope,sans-serif;font-size:2.6rem;
                    font-weight:800;color:#b4aaff;line-height:1.2;">
                    {overall:.1f}<span style="font-size:1.1rem;color:#a5b2c8;"> / 100</span>
                  </div>
                  <div class="iv-muted">Based on the five weighted assessment dimensions.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown("### Overall summary")
            st.write(report.get("summary", ""))

            left, right = st.columns(2)
            with left:
                st.markdown("### ✨ Strengths")
                for item in as_list(report.get("strengths", [])):
                    st.markdown(f"- {item}")
                st.markdown("### Evidence")
                for item in as_list(report.get("evidence", [])):
                    st.markdown(f"- {item}")
            with right:
                st.markdown("### 🎯 Areas to improve")
                for item in as_list(report.get("improvements", [])):
                    st.markdown(f"- {item}")
                st.markdown("### Suggested practice")
                for item in as_list(report.get("practice_topics", [])):
                    st.markdown(f"- {item}")

            st.markdown("---")
            st.markdown("### Answer-by-answer review")
            for idx, item in enumerate(st.session_state.answers, start=1):
                qdata = item.get("question", {})
                qlabel = qdata.get("question", "Interview question")
                with st.expander(f"Question {idx} · {qlabel}"):
                    st.markdown("**Your answer**")
                    st.write(item.get("answer", ""))
                    assessment = item.get("assessment", {})
                    st.markdown("**Evidence from your answer**")
                    st.write(assessment.get("evidence", "No evidence returned."))

                    score_cols = st.columns(5)
                    answer_scores = assessment.get("dimension_scores", {})
                    for col, dimension in zip(score_cols, dimensions):
                        val = answer_scores.get(dimension, 0)
                        col.metric(dimension.replace("_", " ").title(), f"{float(val):.0f}/5")

                    missing = as_list(assessment.get("missing_points", []))
                    errors = as_list(assessment.get("technical_errors", []))
                    if missing:
                        st.markdown("**Points that could be added**")
                        for point in missing:
                            st.markdown(f"- {point}")
                    if errors:
                        st.markdown("**Technical corrections**")
                        for error in errors:
                            st.markdown(f"- {error}")
                    if item.get("followup_question"):
                        st.markdown("**Adaptive follow-up asked**")
                        st.info(item["followup_question"])
                        if item.get("followup_reason"):
                            st.caption(f"Why it was asked: {item['followup_reason']}")
                    st.caption(f"Answer source: {item.get('answer_source', 'Unknown')}")

            st.markdown("---")
            save_col, download_col = st.columns(2)
            with save_col:
                if st.button("Save report locally", use_container_width=True):
                    try:
                        saved_path = save_session(
                            st.session_state.session_id or "session",
                            {
                                "candidate": candidate_name,
                                "role": role,
                                "difficulty": difficulty,
                                "cv_profile": st.session_state.cv_profile,
                                "answers": st.session_state.answers,
                                "report": report,
                                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                            },
                        )
                        st.success(f"Saved locally: {saved_path}")
                    except Exception as exc:
                        st.error(f"Could not save report: {exc}")

            with download_col:
                payload = {
                    "candidate": candidate_name,
                    "role": role,
                    "difficulty": difficulty,
                    "cv_profile": st.session_state.cv_profile,
                    "answers": st.session_state.answers,
                    "report": report,
                }
                st.download_button(
                    "Download report (JSON)",
                    data=json.dumps(payload, indent=2, ensure_ascii=False),
                    file_name="intelliview_feedback.json",
                    mime="application/json",
                    use_container_width=True,
                )

        if st.button("Retry feedback generation"):
            st.session_state.final_report = None
            st.rerun()


# ============================================================
# About tab
# ============================================================
with tab_about:
    st.markdown('<div class="iv-eyebrow">How it works</div>', unsafe_allow_html=True)
    st.markdown("## Built for thoughtful interview practice")
    st.markdown(
        """
        <div class="iv-card">
          <h3>Interview workflow</h3>
          <p class="iv-muted">A focused pipeline connecting your CV, spoken or typed
          answers, adaptive questioning and structured feedback.</p>
          <ol>
            <li><b>CV understanding</b> — extract skills, projects and experience.</li>
            <li><b>Question planning</b> — generate role- and difficulty-aware questions.</li>
            <li><b>Speech transcription</b> — transcribe recordings locally with Whisper base.</li>
            <li><b>Adaptive interview</b> — ask a follow-up based on the previous answer.</li>
            <li><b>Evidence-based feedback</b> — score answers and identify practice areas.</li>
          </ol>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Assessment rubric")
    rubric_cols = st.columns(5)
    for col, (label, weight) in zip(
        rubric_cols,
        [
            ("Technical correctness", "35%"),
            ("Relevance", "20%"),
            ("Completeness", "20%"),
            ("Clarity", "15%"),
            ("Organization", "10%"),
        ],
    ):
        with col:
            st.markdown(
                f'<div class="iv-step"><span>{label}</span><strong>{weight}</strong></div>',
                unsafe_allow_html=True,
            )

    st.markdown("### Evaluation plan")
    st.markdown(
        """
        Evaluate with synthetic or consented CVs and mock interviews. Have two
        human reviewers independently rate question relevance, follow-up quality
        and answer quality.

        | Area | Metric | Suggested protocol |
        |---|---|---|
        | CV extraction | Field-level precision/recall | Compare extracted skills and projects with annotated CVs |
        | Question relevance | 1–5 human rating | Reviewers rate CV-question fit |
        | Transcription | Word error rate (WER) | Compare Whisper output with corrected transcripts |
        | Follow-up quality | 1–5 human rating | Rate context fit and gap relevance |
        | Scoring reliability | Spearman correlation / MAE | Compare AI scores with reviewer consensus |
        | Latency | Median and p95 seconds | Time each pipeline stage |
        """
    )

    st.markdown("### Privacy, fairness and limitations")
    st.markdown(
        """
        - Obtain consent before processing CVs or recordings.
        - Raw audio is not intentionally saved by this app; transcripts may be
          included in a report only when you explicitly save it.
        - With the default Ollama setup, CV text and answer transcripts are sent
          to your local Ollama service. Cloud providers have different data
          handling and should be disclosed if configured.
        - Candidates can type answers instead of recording audio and can correct
          transcripts before assessment.
        - Do not penalize accent or dialect. Test transcription across accents,
          speech rates and recording conditions.
        - Do not infer personality, emotion, honesty, confidence or employability.
        - This prototype is not a validated hiring instrument. Scores must not
          be the sole basis for employment decisions.
        """
    )


st.markdown(
    '<div class="iv-footer">IntelliView · CV-based adaptive technical interview prototype</div>',
    unsafe_allow_html=True,
)
