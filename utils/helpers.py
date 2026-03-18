import pandas as pd


def get_column_safely(df: pd.DataFrame, keywords: list[str]) -> str | None:
    """Find the first column name that contains any of the given keywords (case-insensitive)."""
    for col in df.columns:
        for keyword in keywords:
            if keyword.lower() in col.lower():
                return col
    return None
