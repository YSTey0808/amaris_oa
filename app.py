import re
import streamlit as st
import pandas as pd
from core import data_loader
from ui import tab_preview, tab_stats, tab_ai

st.set_page_config(page_title="Dynamic Data Explorer", page_icon="📊", layout="wide")

_TAB_CSS = """
<style>
.stTabs [data-baseweb="tab-list"] { width: 100%; }
.stTabs [data-baseweb="tab"] { flex: 1; justify-content: center; }
</style>
"""

COMBINED_LABEL = "📊 Combined View"


def _normalize_col_names(df: pd.DataFrame) -> pd.DataFrame:
    """Strip unit suffixes like (g), (mg), (kcal) from column names so datasets merge cleanly."""
    rename = {col: re.sub(r'\s*\([^)]*\)\s*$', '', col).strip() for col in df.columns}
    return df.rename(columns={k: v for k, v in rename.items() if v and v != k})


def _build_combined_df(datasets: dict) -> pd.DataFrame:
    """Concatenate all datasets into one, adding a Source column."""
    parts = []
    for fname, df in datasets.items():
        part = _normalize_col_names(df.copy())
        part.insert(0, "Source", fname)
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


def _render_api_key_section() -> str:
    """Render the API key input with status indicator and setup guide."""
    st.subheader("Groq API Key")
    api_key = st.text_input(
        "API Key",
        type="password",
        placeholder="gsk_...",
        label_visibility="collapsed",
        help="Used only for the AI Analyst tab. Never stored or sent anywhere else.",
    )

    if not api_key:
        st.caption("🔴 Not set — AI Analyst disabled")
        with st.expander("How to get a free key"):
            st.markdown(
                "1. Go to **console.groq.com/keys**\n"
                "2. Sign up for free\n"
                "3. Click **Create API Key**\n"
                "4. Paste it in the field above"
            )
    elif not api_key.startswith("gsk_") or len(api_key) < 20:
        st.caption("🟡 Looks invalid — Groq keys start with `gsk_`")
    else:
        st.caption("🟢 Key active")

    return api_key


def main():
    st.title("📊 Dynamic Data Explorer & AI Analyst")

    # ── Sidebar — first pass: API key + file uploader ─────────────────
    with st.sidebar:
        api_key = _render_api_key_section()
        st.markdown("---")
        st.subheader("📂 Datasets")
        uploaded_files = st.file_uploader(
            "Upload CSV files",
            type="csv",
            accept_multiple_files=True,
            label_visibility="collapsed",
            help="You can upload multiple files at once.",
        )

    if not uploaded_files:
        st.info("👈 Upload a CSV file in the sidebar to get started.")
        return

    datasets = data_loader.process_multiple_files(uploaded_files)
    if not datasets:
        return

    # ── Sidebar — second pass: loaded file cards only ────────────────
    with st.sidebar:
        st.markdown("---")
        for fname, df in datasets.items():
            st.markdown(
                f"✅ **{fname}**  \n"
                f"<span style='color:grey;font-size:12px'>{len(df):,} rows · {len(df.columns)} cols</span>",
                unsafe_allow_html=True,
            )

    # ── Dataset selector — main area ─────────────────────────────────
    if len(datasets) > 1:
        options = [COMBINED_LABEL] + list(datasets.keys())
        sel_col, _ = st.columns([2, 3])
        with sel_col:
            selected_file = st.selectbox("📂 Viewing dataset:", options, label_visibility="visible")
    else:
        selected_file = list(datasets.keys())[0]

    raw_df = (
        _build_combined_df(datasets)
        if selected_file == COMBINED_LABEL
        else datasets[selected_file]
    )
    # Use user-cleaned version if one exists for this file
    current_df = st.session_state.get(f"cleaned_{selected_file}", raw_df)

    st.markdown(_TAB_CSS, unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["🔍 Data Preview", "📊 Stats & Charts", "🤖 AI Analyst"])

    with tab1:
        tab_preview.render(current_df, selected_file, api_key)
    with tab2:
        tab_stats.render(current_df)
    with tab3:
        tab_ai.render(current_df, selected_file, api_key)


if __name__ == "__main__":
    main()
