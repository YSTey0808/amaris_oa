import streamlit as st
import pandas as pd
from core.analyzer import generate_dietary_tags, search_item, filter_by_max_nutrient, get_missing_data_report
from utils.helpers import get_column_safely

_BADGE_CSS = """
<style>
.type-badge {
    display: inline-block;
    padding: 3px 12px;
    border-radius: 20px;
    font-size: 13px;
    font-weight: 600;
    margin-bottom: 8px;
}
.badge-drinks { background: #d4e9e2; color: #00704A; }
.badge-food   { background: #fde8cd; color: #c47a1e; }
.badge-other  { background: #e8e8e8; color: #444;    }
</style>
"""


def _render_badge(selected_file: str) -> None:
    fname = selected_file.lower()
    if "drink" in fname or "beverage" in fname:
        html = '<span class="type-badge badge-drinks">🥤 Drinks</span>'
    elif "food" in fname:
        html = '<span class="type-badge badge-food">🍱 Food</span>'
    else:
        html = '<span class="type-badge badge-other">📄 Dataset</span>'
    st.markdown(html, unsafe_allow_html=True)


def _apply_filters(df: pd.DataFrame, search_query: str,
                   max_cals, max_fat, max_carbs, max_fiber,
                   selected_tags: list) -> pd.DataFrame:
    """Apply search and nutrient filters to a DataFrame."""
    df = search_item(df, search_query)
    if max_cals is not None:
        df = filter_by_max_nutrient(df, ['calorie', 'cals'], max_cals)
    if max_fat is not None:
        df = filter_by_max_nutrient(df, ['fat'], max_fat)
    if max_carbs is not None:
        df = filter_by_max_nutrient(df, ['carb', 'sugar'], max_carbs)
    if max_fiber is not None:
        df = filter_by_max_nutrient(df, ['fiber'], max_fiber)
    if selected_tags:
        df = df[df["Dietary Profile"].isin(selected_tags)]
    return df


def _render_data_quality(df: pd.DataFrame, selected_file: str) -> None:
    """Show missing data report with a mode selector and single Apply button."""
    clean_key = f"cleaned_{selected_file}"

    # Check cleaned state FIRST — cleaned df has 0 NaN so we must check before report
    if clean_key in st.session_state:
        with st.expander("✅ Dataset cleaned", expanded=False):
            if st.button("↩️ Revert to original data", key=f"revert_{selected_file}"):
                del st.session_state[clean_key]
                st.rerun()
        return

    report = get_missing_data_report(df)
    if report["total_missing_cells"] == 0:
        return

    pct_rows = round(report["affected_rows"] / report["total_rows"] * 100, 1)

    with st.expander(
        f"⚠️ Missing Data — {report['affected_rows']} rows affected ({pct_rows}%)",
        expanded=True,
    ):
        # ── Per-column breakdown ──────────────────────────────────────
        col_data = [
            {"Column": col,
             "Missing": cnt,
             "% of rows": f"{round(cnt / report['total_rows'] * 100, 1)}%"}
            for col, cnt in report["missing_per_col"].items()
        ]
        st.dataframe(pd.DataFrame(col_data), use_container_width=True, hide_index=True)

        # ── Mode selector ─────────────────────────────────────────────
        mode_descriptions = {
            "📊 Fill with Median": "Replaces each missing value with that column's median. Fast and safe.",
            "🔲 Keep as N/A":      "Leaves missing cells empty — useful if you want to see the raw data unchanged.",
            "🗑️ Drop rows":        "Removes every row that has at least one missing value. Simple but loses data.",
        }
        modes = list(mode_descriptions.keys())
        mode = st.radio(
            "Fix strategy:",
            modes,
            index=0,
            horizontal=True,
            key=f"mode_{selected_file}",
        )
        st.caption(mode_descriptions[mode])

        # ── Apply button ──────────────────────────────────────────────
        if st.button("Apply", type="primary", key=f"apply_{selected_file}", use_container_width=False):

            if mode == "🗑️ Drop rows":
                cleaned = df.dropna().reset_index(drop=True)
                st.session_state[clean_key] = cleaned
                st.success(f"Dropped {report['affected_rows']} rows. {len(cleaned)} remain.")
                st.rerun()

            elif mode == "📊 Fill with Median":
                cleaned = df.copy()
                for col in cleaned.select_dtypes(include='number').columns:
                    cleaned[col] = cleaned[col].fillna(cleaned[col].median())
                st.session_state[clean_key] = cleaned
                st.success("Filled missing values with column medians.")
                st.rerun()

            elif mode == "🔲 Keep as N/A":
                st.session_state[clean_key] = df.copy()
                st.success("No changes made — missing cells kept as N/A.")
                st.rerun()


def render(current_df: pd.DataFrame, selected_file: str, api_key: str = "") -> None:
    """Render the Data Preview tab."""
    st.markdown(_BADGE_CSS, unsafe_allow_html=True)

    # ── Header row: title + shape ─────────────────────────────────────
    h_left, h_right = st.columns([3, 1])
    with h_left:
        st.header(selected_file)
        _render_badge(selected_file)
    with h_right:
        st.metric("Rows", f"{len(current_df):,}")
        st.metric("Columns", len(current_df.columns))

    try:
        display_df = generate_dietary_tags(current_df)
    except Exception:
        display_df = current_df

    # ── Search bar ────────────────────────────────────────────────────
    search_query = st.text_input(
        "Search",
        label_visibility="collapsed",
        placeholder="🔍 Search by item name…",
    )

    # ── Filter panel ──────────────────────────────────────────────────
    with st.expander("⚙️ Filters", expanded=False):
        cal_col   = get_column_safely(display_df, ['calorie', 'cals'])
        fat_col   = get_column_safely(display_df, ['fat'])
        carb_col  = get_column_safely(display_df, ['carb', 'sugar'])
        fiber_col = get_column_safely(display_df, ['fiber'])

        f1, f2, f3, f4 = st.columns(4)

        with f1:
            if cal_col:
                cal_max  = max(int(display_df[cal_col].max()), 1000)
                max_cals = st.slider("Max Calories", 0, cal_max, cal_max, 50)
            else:
                max_cals = None
                st.caption("No calorie column found")

        with f2:
            if fat_col:
                fat_max = int(display_df[fat_col].max()) + 1
                max_fat = st.slider("Max Fat (g)", 0, fat_max, fat_max)
            else:
                max_fat = None
                st.caption("No fat column found")

        with f3:
            if carb_col:
                carb_max  = int(display_df[carb_col].max()) + 1
                max_carbs = st.slider("Max Carbs (g)", 0, carb_max, carb_max)
            else:
                max_carbs = None
                st.caption("No carb column found")

        with f4:
            if fiber_col:
                fiber_max = int(display_df[fiber_col].max()) + 1
                max_fiber = st.slider("Max Fiber (g)", 0, fiber_max, fiber_max)
            else:
                max_fiber = None
                st.caption("No fiber column found")

        if "Dietary Profile" in display_df.columns:
            all_tags = sorted(display_df["Dietary Profile"].dropna().unique().tolist())
            selected_tags = st.multiselect(
                "Dietary Profile filter",
                options=all_tags,
                default=[],
                help="Leave empty to show all.",
            )
        else:
            selected_tags = []

    # ── Row count + download ──────────────────────────────────────────
    filtered_df = _apply_filters(display_df, search_query, max_cals, max_fat, max_carbs, max_fiber, selected_tags)
    total  = len(display_df)
    shown  = len(filtered_df)
    active = sum([
        search_query != "",
        max_cals  is not None and cal_col  and max_cals  < max(int(display_df[cal_col].max()),  1000),
        max_fat   is not None and fat_col  and max_fat   < int(display_df[fat_col].max())  + 1,
        max_carbs is not None and carb_col and max_carbs < int(display_df[carb_col].max()) + 1,
        max_fiber is not None and fiber_col and max_fiber < int(display_df[fiber_col].max()) + 1,
        len(selected_tags) > 0,
    ])

    info_col, dl_col = st.columns([3, 1])
    with info_col:
        if shown < total:
            st.caption(f"Showing **{shown:,}** of {total:,} items &nbsp;·&nbsp; {active} filter(s) active")
        else:
            st.caption(f"Showing all **{total:,}** items")
    with dl_col:
        st.download_button(
            label="⬇️ Download CSV",
            data=filtered_df.to_csv(index=False),
            file_name=f"filtered_{selected_file}",
            mime="text/csv",
            use_container_width=True,
        )

    # ── Data Quality ──────────────────────────────────────────────────
    _render_data_quality(current_df, selected_file)

    # ── Data table — apply filters on top of cleaned base if available ─
    clean_key = f"cleaned_{selected_file}"
    base_df   = st.session_state.get(clean_key, display_df)
    table_df  = _apply_filters(base_df, search_query, max_cals, max_fat, max_carbs, max_fiber, selected_tags)

    st.dataframe(table_df, use_container_width=True, hide_index=True)
