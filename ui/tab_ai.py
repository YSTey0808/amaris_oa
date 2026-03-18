import streamlit as st
import pandas as pd
from services.llm_service import analyze_dataset_context, answer_user_query

_DEEP_ANALYSIS = "🔍 Run Deep Analysis"

QUICK_QUESTIONS = [
    _DEEP_ANALYSIS,
    "What's the healthiest item in this dataset?",
    "Which item has the most sugar?",
    "What are the top 3 highest calorie items?",
    "How does the average calorie compare to the median?",
    "Which items would suit a low-carb diet?",
]


def render(current_df: pd.DataFrame, selected_file: str, api_key: str) -> None:
    """Render the AI Analyst tab — single chat interface."""
    st.header("AI Analyst")

    # ── Session state ─────────────────────────────────────────────────
    chat_key = f"chat_{selected_file}"
    if chat_key not in st.session_state:
        st.session_state[chat_key] = []
    if "pending_question" not in st.session_state:
        st.session_state.pending_question = ""

    # ── Chat history ──────────────────────────────────────────────────
    for msg in st.session_state[chat_key]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # ── Quick question chips ──────────────────────────────────────────
    st.caption("Quick actions:")
    cols = st.columns(len(QUICK_QUESTIONS))
    for col, q in zip(cols, QUICK_QUESTIONS):
        if col.button(q, key=f"chip_{q}", use_container_width=True):
            st.session_state.pending_question = q

    # ── Chat input ────────────────────────────────────────────────────
    user_input = st.chat_input("Ask anything about this dataset…")
    question = user_input or st.session_state.pop("pending_question", "") or ""

    if not question:
        if st.session_state[chat_key]:
            if st.button("Clear chat"):
                st.session_state[chat_key] = []
                st.rerun()
        return

    if not api_key:
        st.error("Please enter a Groq API Key in the sidebar.")
        return

    # ── Route: deep analysis vs normal Q&A ───────────────────────────
    if question == _DEEP_ANALYSIS:
        with st.chat_message("assistant"):
            with st.spinner("Running deep analysis…"):
                answer = analyze_dataset_context(api_key, selected_file, "", df=current_df)
            if "Error" in answer:
                st.error(answer)
                return
            st.markdown(answer)
        st.session_state[chat_key].append({"role": "assistant", "content": answer})
    else:
        st.session_state[chat_key].append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Thinking…"):
                history_ctx = "\n".join(
                    f"{m['role'].upper()}: {m['content']}"
                    for m in st.session_state[chat_key][:-1]
                )
                answer = answer_user_query(
                    api_key, current_df, question,
                    filename=selected_file,
                    chat_history=history_ctx,
                )
            st.markdown(answer)
        st.session_state[chat_key].append({"role": "assistant", "content": answer})

    st.rerun()
