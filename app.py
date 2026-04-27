"""
app.py
-------
The main Streamlit app — this is what you run.

HOW TO RUN:
  streamlit run app.py

HOW IT WORKS:
  1. User pastes notes OR uploads a .txt file
  2. App sends it to Gemini via gemini_helper.py
  3. Results appear in 3 tabs: Summary | Key Points | Quiz
"""

import streamlit as st
from gemini_helper import setup_gemini, summarise_notes

# ── PAGE CONFIG ────────────────────────────────────────────────────────────────
# This must be the FIRST Streamlit call in your script
st.set_page_config(
    page_title="AI Study Notes Summariser",
    page_icon="📚",
    layout="centered"
)

# ── CUSTOM CSS ─────────────────────────────────────────────────────────────────
# Small styling tweaks to make it look clean and professional
st.markdown("""
<style>
    /* Make the main title pop */
    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1a56c4;
        margin-bottom: 0;
    }
    .sub-title {
        font-size: 1rem;
        color: #666;
        margin-top: 0.2rem;
        margin-bottom: 1.5rem;
    }
    /* Style the quiz cards */
    .quiz-card {
        background: #f8f9ff;
        border-left: 4px solid #1a56c4;
        border-radius: 8px;
        padding: 14px 18px;
        margin-bottom: 12px;
    }
    .quiz-q {
        font-weight: 600;
        color: #1a1a2e;
        margin-bottom: 6px;
    }
    .quiz-a {
        color: #2d6a4f;
        font-size: 0.93rem;
    }
    /* Key point pills */
    .kp-item {
        background: #e8f4fd;
        border-radius: 8px;
        padding: 10px 14px;
        margin-bottom: 8px;
        color: #0d2a5a;
        font-size: 0.95rem;
    }
    /* Difficulty badge colours */
    .badge-easy   { background:#d4edda; color:#155724; padding:4px 12px; border-radius:20px; font-size:0.85rem; font-weight:600; }
    .badge-medium { background:#fff3cd; color:#856404; padding:4px 12px; border-radius:20px; font-size:0.85rem; font-weight:600; }
    .badge-hard   { background:#f8d7da; color:#721c24; padding:4px 12px; border-radius:20px; font-size:0.85rem; font-weight:600; }
</style>
""", unsafe_allow_html=True)


# ── HEADER ─────────────────────────────────────────────────────────────────────
st.markdown('<p class="main-title">📚 AI Study Notes Summariser</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-title">Paste your notes or upload a .txt file — get a summary, key points & a quiz instantly.</p>', unsafe_allow_html=True)
st.divider()


# ── LOAD GEMINI (once, cached so it doesn't reload on every button click) ──────
@st.cache_resource
def load_model():
    """
    st.cache_resource means this runs only ONCE when the app starts.
    Gemini model is shared across all sessions efficiently.
    """
    try:
        return setup_gemini()
    except ValueError as e:
        return str(e)   # return the error message as a string

model_or_error = load_model()

# If model failed to load, show a clear setup guide and stop
if isinstance(model_or_error, str):
    st.error("⚠️ API Key Setup Required")
    st.code(model_or_error)
    st.stop()   # don't show the rest of the app

model = model_or_error


# ── INPUT SECTION ──────────────────────────────────────────────────────────────
st.subheader("Step 1 — Enter your study notes")

# Two ways to give input: type/paste OR upload a file
input_method = st.radio(
    "How do you want to add your notes?",
    ["✍️  Type or paste text", "📄  Upload a .txt file"],
    horizontal=True
)

notes_text = ""   # will hold the final text

if input_method == "✍️  Type or paste text":
    notes_text = st.text_area(
        label="Paste your notes here",
        placeholder="e.g. The water cycle describes how water evaporates from the surface of the earth, rises into the atmosphere, cools and condenses into rain or snow in clouds, and falls again to the surface...",
        height=250,
        help="Minimum 50 words required"
    )
    # Live word count so user knows if they have enough
    word_count = len(notes_text.split()) if notes_text.strip() else 0
    count_color = "green" if word_count >= 50 else "red"
    st.markdown(f"Word count: :{count_color}[**{word_count}**] (minimum 50)")

else:
    uploaded_file = st.file_uploader(
        "Upload a .txt file",
        type=["txt"],
        help="Only plain text files are supported"
    )
    if uploaded_file is not None:
        # Read the file content as a string
        notes_text = uploaded_file.read().decode("utf-8")
        word_count = len(notes_text.split())
        st.success(f"✅ File loaded — {word_count} words detected")
        # Show a preview of the first 300 characters
        with st.expander("Preview your file"):
            st.text(notes_text[:300] + ("..." if len(notes_text) > 300 else ""))

st.divider()


# ── SUMMARISE BUTTON ───────────────────────────────────────────────────────────
st.subheader("Step 2 — Generate your summary")

col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    generate_btn = st.button(
        "✨ Summarise my notes",
        use_container_width=True,
        type="primary"
    )

if generate_btn:
    # Validate: must have some text
    if not notes_text.strip():
        st.warning("Please add some notes first — either type them or upload a file.")
    else:
        # Show a spinner while Gemini is thinking
        with st.spinner("🤖 Gemini is reading your notes..."):
            try:
                result = summarise_notes(model, notes_text)

                # ── Save result in session state ──────────────────────────────
                # session_state persists across re-runs so the result
                # doesn't disappear when the user clicks something else
                st.session_state["result"] = result
                st.session_state["raw_text"] = notes_text

            except ValueError as e:
                # This catches our custom guardrail errors (e.g. too short)
                st.error(f"⚠️ {str(e)}")
            except Exception as e:
                # This catches network errors, API errors, etc.
                st.error(f"Something went wrong: {str(e)}")
                st.info("Try again in a few seconds — Gemini may have had a brief hiccup.")


# ── RESULTS SECTION ────────────────────────────────────────────────────────────
# Only show results if we have them stored in session_state
if "result" in st.session_state:
    result = st.session_state["result"]
    st.divider()
    st.subheader("Step 3 — Your results")

    # ── TOP INFO ROW ──────────────────────────────────────────────────────────
    info_col1, info_col2 = st.columns(2)

    with info_col1:
        st.markdown("**Topic detected:**")
        st.info(f"📖 {result.get('topic_guess', 'General topic')}")

    with info_col2:
        difficulty = result.get("difficulty", "medium").lower()
        badge_class = f"badge-{difficulty}"
        st.markdown("**Difficulty level:**")
        st.markdown(
            f'<span class="{badge_class}">{difficulty.capitalize()}</span>',
            unsafe_allow_html=True
        )

    st.write("")   # spacer

    # ── THREE TABS ────────────────────────────────────────────────────────────
    tab1, tab2, tab3 = st.tabs(["📝 Summary", "💡 Key Points", "❓ Quiz"])

    # ── TAB 1: SUMMARY ────────────────────────────────────────────────────────
    with tab1:
        st.markdown("### Summary")
        st.write(result.get("summary", "No summary available."))

        # Download button — saves the summary as a .txt file
        summary_download = (
            f"TOPIC: {result.get('topic_guess', '')}\n"
            f"DIFFICULTY: {result.get('difficulty', '')}\n\n"
            f"SUMMARY\n{'='*40}\n{result.get('summary', '')}\n\n"
            f"KEY POINTS\n{'='*40}\n"
            + "\n".join(f"• {kp}" for kp in result.get("key_points", []))
        )
        st.download_button(
            label="⬇️ Download summary as .txt",
            data=summary_download,
            file_name="study_summary.txt",
            mime="text/plain"
        )

    # ── TAB 2: KEY POINTS ─────────────────────────────────────────────────────
    with tab2:
        st.markdown("### Key Points")
        key_points = result.get("key_points", [])
        if key_points:
            for i, point in enumerate(key_points, 1):
                st.markdown(
                    f'<div class="kp-item"><strong>{i}.</strong> {point}</div>',
                    unsafe_allow_html=True
                )
        else:
            st.write("No key points were extracted.")

    # ── TAB 3: QUIZ ───────────────────────────────────────────────────────────
    with tab3:
        st.markdown("### Quiz yourself!")
        st.caption("Try to answer each question before revealing the answer.")
        quiz = result.get("quiz", [])

        if quiz:
            for i, item in enumerate(quiz, 1):
                question = item.get("question", "")
                answer   = item.get("answer", "")

                st.markdown(
                    f'<div class="quiz-card">'
                    f'<div class="quiz-q">Q{i}. {question}</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )

                # Each answer is hidden behind an expander
                with st.expander(f"Reveal answer to Q{i}"):
                    st.markdown(
                        f'<div class="quiz-a">✅ {answer}</div>',
                        unsafe_allow_html=True
                    )
        else:
            st.write("No quiz questions were generated.")

    # ── CLEAR BUTTON ──────────────────────────────────────────────────────────
    st.divider()
    if st.button("🔄 Start over with new notes"):
        del st.session_state["result"]
        del st.session_state["raw_text"]
        st.rerun()


# ── FOOTER ─────────────────────────────────────────────────────────────────────
st.markdown("---")
st.caption("Built with Python · Streamlit · Google Gemini API  |  Cognizant Ace Team Portfolio Project")