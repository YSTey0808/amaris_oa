import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import plotly.express as px
from core.analyzer import calculate_basic_stats
from services.llm_service import get_insight_chart_data
from utils.helpers import get_column_safely


def _render_watchlist(stats: dict) -> None:
    """3-column watchlist: Watch Out / Smart Pick / Nutrition Stars."""
    st.subheader("Watchlist")

    col_warn, col_good, col_star = st.columns(3)

    with col_warn:
        st.markdown("#### ⚠️ Watch Out")
        if v := stats.get("Highest Calorie Item"):
            st.error(f"**Most Caloric**\n\n{v}")
        if v := stats.get("Highest Sodium Item"):
            st.error(f"**Most Sodium**\n\n{v}")
        if v := stats.get("Highest Carb Item"):
            st.warning(f"**Most Carbs/Sugar**\n\n{v}")

    with col_good:
        st.markdown("#### ✅ Smart Pick")
        if v := stats.get("Lowest Calorie Item"):
            st.success(f"**Lowest Calorie**\n\n{v}")
        if v := stats.get("Best Protein Efficiency"):
            st.success(f"**Best Protein/Cal Ratio**\n\n{v}")

    with col_star:
        st.markdown("#### 💪 Nutrition Stars")
        if v := stats.get("Highest Protein Item"):
            st.info(f"**Highest Protein**\n\n{v}")
        if v := stats.get("Median Calories"):
            st.info(f"**Median Calories**\n\n{v}")
        if v := stats.get("75th Percentile Calories"):
            st.info(f"**75th Percentile**\n\n{v}")


def _render_top_bottom_chart(insight: dict) -> None:
    """Side-by-side horizontal bar chart: top 5 and bottom 5 items by calorie."""
    top5    = insight["top5"]
    bottom5 = insight["bottom5"]
    cal_col  = insight["cal_col"]
    item_col = insight["item_col"]

    fig, axes = plt.subplots(1, 2, figsize=(13, 4))
    fig.patch.set_facecolor('#0E1117')

    for ax, df_slice, color, title in [
        (axes[0], top5,    '#C0392B', 'Top 5 Highest Calorie'),
        (axes[1], bottom5, '#00704A', 'Top 5 Lowest Calorie'),
    ]:
        ax.set_facecolor('#0E1117')
        bars = ax.barh(df_slice[item_col], df_slice[cal_col], color=color)
        ax.set_xlabel('Calories (kcal)', color='white')
        ax.set_title(title, color='white', fontsize=11)
        ax.tick_params(colors='white')
        ax.spines[:].set_color('#333')
        for bar, val in zip(bars, df_slice[cal_col]):
            ax.text(bar.get_width() + 2, bar.get_y() + bar.get_height() / 2,
                    f'{int(val)}', va='center', color='white', fontsize=9)
        ax.invert_yaxis()

    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


def _render_scatter(df: pd.DataFrame, x_col: str, y_col: str, item_col: str) -> None:
    """Interactive Plotly scatter with user-selected X and Y axes."""
    plot_df = df.dropna(subset=[x_col, y_col])
    fig = px.scatter(
        plot_df,
        x=x_col,
        y=y_col,
        hover_name=item_col,
        color_discrete_sequence=['#00704A'],
    )
    fig.update_traces(marker=dict(size=8, opacity=0.75))
    fig.update_layout(
        title=f'{x_col} vs {y_col} — hover a dot to see the item name',
        plot_bgcolor='#0E1117',
        paper_bgcolor='#0E1117',
        font_color='white',
        xaxis=dict(gridcolor='#333'),
        yaxis=dict(gridcolor='#333'),
    )
    st.plotly_chart(fig, use_container_width=True)


def _render_distribution(df: pd.DataFrame, cal_col: str, item_col: str, selected_item: str) -> None:
    """Histogram of all calorie values with a marker showing where the selected item sits."""
    values = df[cal_col].dropna()
    item_rows = df[df[item_col].str.lower() == selected_item.lower()]

    fig, ax = plt.subplots(figsize=(6, 4))
    fig.patch.set_facecolor('#0E1117')
    ax.set_facecolor('#0E1117')
    ax.hist(values, bins=25, color='#1a5c3a', edgecolor='#0E1117', alpha=0.9)

    if not item_rows.empty:
        item_cal = float(item_rows.iloc[0][cal_col])
        pct = float((values < item_cal).mean() * 100)
        ax.axvline(item_cal, color='#CBA258', linewidth=2.5, linestyle='--')
        ymax = ax.get_ylim()[1]
        label = f'{selected_item[:18]}\n{int(item_cal)} kcal  |  {pct:.0f}th %ile'
        ax.text(item_cal + values.max() * 0.01, ymax * 0.88, label,
                color='#CBA258', fontsize=8.5, va='top')

    ax.set_xlabel('Calories (kcal)', color='white')
    ax.set_ylabel('# Items', color='white')
    ax.set_title('Where does this item rank?', color='white', fontsize=11)
    ax.tick_params(colors='white')
    ax.spines[:].set_color('#333')
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


def _render_macro_donut(df: pd.DataFrame, item_name: str, item_col: str,
                         fat_col: str, carb_col: str, protein_col: str) -> None:
    """Donut chart showing Fat / Carbs / Protein breakdown for the selected item."""
    item_rows = df[df[item_col].str.lower() == item_name.lower()]
    if item_rows.empty:
        return

    row   = item_rows.iloc[0]
    sizes = [row[fat_col], row[carb_col], row[protein_col]]
    if sum(sizes) == 0:
        st.info("No macro data for this item.")
        return

    fig, ax = plt.subplots(figsize=(4, 4))
    fig.patch.set_facecolor('#0E1117')
    ax.set_facecolor('#0E1117')
    fig.subplots_adjust(top=0.85, bottom=0.18)

    colors = ['#00704A', '#CBA258', '#D4E9E2']
    wedges, _, autotexts = ax.pie(
        sizes, labels=None, autopct='%1.1f%%', startangle=140,
        colors=colors, pctdistance=0.78,
        wedgeprops=dict(width=0.38, edgecolor='#0E1117', linewidth=2),
    )
    for at in autotexts:
        at.set_color('white')
        at.set_fontsize(10)
        at.set_fontweight('bold')

    ax.legend(
        wedges,
        [f'Fat  {row[fat_col]}g', f'Carbs  {row[carb_col]}g', f'Protein  {row[protein_col]}g'],
        loc='lower center', bbox_to_anchor=(0.5, -0.22),
        frameon=False, labelcolor='white', fontsize=9, ncol=3,
    )
    ax.set_title(f'Macro Breakdown\n{item_name[:25]}', color='white', fontsize=10, pad=10)
    st.pyplot(fig)
    plt.close(fig)


def render(current_df: pd.DataFrame) -> None:
    """Render the Stats & Charts tab."""
    st.header("Nutritional Profile")
    try:
        stats = calculate_basic_stats(current_df)

        if stats and "Avg Calories" in stats:
            # ── Top metric cards always visible ──────────────────────
            c1, c2, c3, c4, c5 = st.columns(5)
            c1.metric("Avg Calories", stats.get("Avg Calories", "-"))
            c2.metric("Avg Protein",  stats.get("Avg Protein",  "-"))
            c3.metric("Avg Carbs",    stats.get("Avg Carbs",    "-"))
            c4.metric("Avg Fiber",    stats.get("Avg Fiber",    "-"))
            c5.metric("Avg Sodium",   stats.get("Avg Sodium",   "-"))

            st.markdown("---")

            # ── Inner tabs — no more scrolling ────────────────────────
            cal_col     = get_column_safely(current_df, ['calorie', 'cals'])
            fat_col     = get_column_safely(current_df, ['fat'])
            carb_col    = get_column_safely(current_df, ['carb', 'sugar'])
            protein_col = get_column_safely(current_df, ['protein'])
            item_col    = get_column_safely(current_df, ['item', 'name', 'beverage'])

            t_watch, t_rank, t_compare, t_inspect = st.tabs(
                ["Watchlist", "Rankings", "Compare", "Item Inspector"]
            )

            with t_watch:
                _render_watchlist(stats)

            with t_rank:
                insight = get_insight_chart_data(current_df)
                if insight:
                    _render_top_bottom_chart(insight)
                else:
                    st.info("No calorie data found for chart.")

            with t_compare:
                numeric_cols = current_df.select_dtypes(include='number').columns.tolist()
                if len(numeric_cols) >= 2 and item_col:
                    default_x = numeric_cols.index(cal_col) if cal_col in numeric_cols else 0
                    default_y = numeric_cols.index(fat_col) if fat_col in numeric_cols else min(1, len(numeric_cols) - 1)
                    cx, cy = st.columns(2)
                    x_col = cx.selectbox("X axis", numeric_cols, index=default_x)
                    y_col = cy.selectbox("Y axis", numeric_cols, index=default_y)
                    _render_scatter(current_df, x_col, y_col, item_col)
                else:
                    st.info("Need at least 2 numeric columns for a scatter plot.")

            with t_inspect:
                if item_col and cal_col:
                    selected_item = st.selectbox(
                        "Select an item:", current_df[item_col].dropna().unique()
                    )
                    left, right = st.columns([1.2, 1])
                    with left:
                        _render_distribution(current_df, cal_col, item_col, selected_item)
                    with right:
                        if fat_col and carb_col and protein_col:
                            _render_macro_donut(
                                current_df, selected_item, item_col,
                                fat_col, carb_col, protein_col,
                            )
                        else:
                            st.info("Fat / carbs / protein columns not found.")
                else:
                    st.info("Item and calorie columns required for Item Inspector.")

        else:
            # Generic dataset fallback
            cols = st.columns(len(stats))
            for i, (metric_name, metric_value) in enumerate(stats.items()):
                cols[i].metric(metric_name, metric_value)

    except Exception as e:
        st.warning(f"Could not calculate stats: {e}")
