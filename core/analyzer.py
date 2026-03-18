import pandas as pd
from utils.helpers import get_column_safely


def calculate_basic_stats(df: pd.DataFrame) -> dict:
    """Calculate nutritional stats. Returns averages + extremes if nutritional columns exist,
    otherwise returns a generic data profile."""
    stats = {}
    cal_col = get_column_safely(df, ['calorie', 'cals'])

    if cal_col:
        item_col     = get_column_safely(df, ['item', 'name', 'beverage'])
        protein_col  = get_column_safely(df, ['protein'])
        carb_col     = get_column_safely(df, ['carb', 'sugar'])
        fiber_col    = get_column_safely(df, ['fiber'])
        sodium_col   = get_column_safely(df, ['sodium'])

        # Core averages
        stats["Avg Calories"] = f"{round(df[cal_col].mean(), 1)} kcal"
        if protein_col:
            stats["Avg Protein"] = f"{round(df[protein_col].mean(), 1)} g"
        if carb_col:
            stats["Avg Carbs"] = f"{round(df[carb_col].mean(), 1)} g"
        if fiber_col:
            stats["Avg Fiber"] = f"{round(df[fiber_col].mean(), 1)} g"
        if sodium_col:
            stats["Avg Sodium"] = f"{round(df[sodium_col].mean(), 1)} mg"

        # Watchlist extremes
        if item_col:
            stats["Highest Calorie Item"] = (
                f"{df.loc[df[cal_col].idxmax(), item_col]} ({df[cal_col].max()} kcal)"
            )
            stats["Lowest Calorie Item"] = (
                f"{df.loc[df[cal_col].idxmin(), item_col]} ({df[cal_col].min()} kcal)"
            )
            if protein_col:
                stats["Highest Protein Item"] = (
                    f"{df.loc[df[protein_col].idxmax(), item_col]} ({df[protein_col].max()} g)"
                )
                eff = df[protein_col] / df[cal_col].replace(0, float('nan'))
                best_idx = eff.idxmax()
                stats["Best Protein Efficiency"] = (
                    f"{df.loc[best_idx, item_col]} ({round(eff[best_idx] * 100, 1)}g protein per 100 kcal)"
                )
            if carb_col:
                stats["Highest Carb Item"] = (
                    f"{df.loc[df[carb_col].idxmax(), item_col]} ({df[carb_col].max()} g)"
                )
            if sodium_col:
                stats["Highest Sodium Item"] = (
                    f"{df.loc[df[sodium_col].idxmax(), item_col]} ({df[sodium_col].max()} mg)"
                )

        # Advanced distribution stats
        stats["Median Calories"]          = f"{round(df[cal_col].median(), 1)} kcal"
        stats["Calories Std Dev"]         = f"{round(df[cal_col].std(), 1)} kcal"
        stats["75th Percentile Calories"] = f"{round(df[cal_col].quantile(0.75), 1)} kcal"
        if protein_col:
            stats["Median Protein"] = f"{round(df[protein_col].median(), 1)} g"
        if carb_col:
            stats["Median Carbs"] = f"{round(df[carb_col].median(), 1)} g"

        return stats

    # Generic fallback for non-nutritional datasets
    stats["Total Rows"]          = f"{len(df):,}"
    stats["Total Columns"]       = len(df.columns)
    stats["Missing Values"]      = f"{df.isnull().sum().sum():,}"
    stats["Numerical Columns"]   = len(df.select_dtypes(include='number').columns)
    return stats


def generate_dietary_tags(df: pd.DataFrame) -> pd.DataFrame:
    """Append a 'Dietary Profile' column based on vectorized nutritional thresholds."""
    tagged_df   = df.copy()
    cal_col     = get_column_safely(tagged_df, ['calorie', 'cals'])
    protein_col = get_column_safely(tagged_df, ['protein'])
    carb_col    = get_column_safely(tagged_df, ['carb', 'sugar'])

    if not all([cal_col, protein_col, carb_col]):
        return tagged_df

    cals    = tagged_df[cal_col]
    protein = tagged_df[protein_col]
    carbs   = tagged_df[carb_col]

    tag_masks = {
        "💪 High Protein":    protein >= 15,
        "📉 Low Calorie":      (cals > 0) & (cals <= 150),
        "🥑 Keto-Friendly":    carbs <= 15,
        "⚠️ High Carb/Sugar": carbs >= 50,
    }

    tag_frame = pd.DataFrame(tag_masks)
    tagged_df["Dietary Profile"] = tag_frame.apply(
        lambda row: " | ".join(row.index[row]) or "Standard", axis=1
    )
    return tagged_df


def get_missing_data_report(df: pd.DataFrame) -> dict:
    """Return a summary of missing data: per-column counts and which rows are affected."""
    missing_per_col = df.isnull().sum()
    missing_per_col = missing_per_col[missing_per_col > 0]
    affected_rows   = df[df.isnull().any(axis=1)]

    return {
        "total_missing_cells": int(df.isnull().sum().sum()),
        "affected_rows":       len(affected_rows),
        "total_rows":          len(df),
        "missing_per_col":     missing_per_col.to_dict(),
        "affected_index":      affected_rows.index.tolist(),
    }


def search_item(df: pd.DataFrame, query: str) -> pd.DataFrame:
    """Filter rows whose item name contains the query string (case-insensitive)."""
    item_col = get_column_safely(df, ['item', 'name', 'beverage'])
    if not item_col or not query:
        return df
    return df[df[item_col].str.contains(query, case=False, na=False)]


def filter_by_max_nutrient(df: pd.DataFrame, keywords: list[str], max_val: float) -> pd.DataFrame:
    """Filter rows to those at or below the given nutrient threshold. Rows with NaN are kept."""
    col = get_column_safely(df, keywords)
    if not col:
        return df
    return df[df[col].isna() | (df[col] <= max_val)]
