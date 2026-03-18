import json
from groq import Groq
import pandas as pd

MODEL_NAME = "llama-3.3-70b-versatile"

# Column unit mapping for nutritional data
COLUMN_UNITS = {
    'calories': 'kcal',
    'cals': 'kcal',
    'protein': 'g',
    'carb': 'g',
    'sugar': 'g',
    'fat': 'g',
    'sodium': 'mg',
    'fiber': 'g',
}

NUTRITIONAL_INDICATORS = {'calorie', 'cals', 'protein', 'carb', 'sugar', 'fat', 'sodium', 'fiber'}


def get_column_metadata(df: pd.DataFrame) -> dict:
    """Detect column types, units, and data quality issues."""
    metadata = {
        "columns": [],
        "is_nutritional": False,
        "data_quality": {
            "total_rows": len(df),
            "missing_values": int(df.isnull().sum().sum()),
            "notes": []
        }
    }

    # Detect if this is nutritional data
    nutritional_cols_found = [col for col in df.columns for indicator in NUTRITIONAL_INDICATORS if indicator.lower() in col.lower()]
    metadata["is_nutritional"] = len(nutritional_cols_found) > 0

    # Process each column
    for col in df.columns:
        col_info = {"name": col}

        if df[col].dtype in ['int64', 'float64']:
            col_info["type"] = "numeric"
            col_info["min"] = float(df[col].min())
            col_info["max"] = float(df[col].max())
            col_info["avg"] = round(float(df[col].mean()), 1)
            col_info["unit"] = next((v for k, v in COLUMN_UNITS.items() if k.lower() in col.lower()), None)
        else:
            col_info["type"] = "categorical"
            col_info["unique_count"] = df[col].nunique()
            col_info["examples"] = df[col].dropna().unique()[:3].tolist()

        metadata["columns"].append(col_info)

    # Detect data quality issues
    if metadata["data_quality"]["missing_values"] > 0:
        missing_pct = (metadata["data_quality"]["missing_values"] / (len(df) * len(df.columns))) * 100
        metadata["data_quality"]["notes"].append(f"{missing_pct:.1f}% of cells are missing values")

    return metadata


def format_dataframe_for_llm(df: pd.DataFrame, max_rows: int = 100) -> dict:
    """
    Convert DataFrame to structured JSON format with metadata and intelligent sampling.
    If data is small, includes full dataset. If large, includes stratified sample + stats.
    """
    metadata = get_column_metadata(df)

    # Determine if we need to sample
    should_sample = len(df) > max_rows

    if should_sample:
        # Stratified sample: take first, middle, and end rows
        n = len(df)
        sample_indices = []
        # First 5 rows
        sample_indices.extend(range(0, min(5, n)))
        # Middle rows (avoid index errors)
        if n > 10:
            mid_start = max(5, n//2 - 2)
            mid_end = min(n, n//2 + 3)
            sample_indices.extend(range(mid_start, mid_end))
        # Last 5 rows
        sample_indices.extend(range(max(5, n - 5), n))

        sample_indices = list(set(sample_indices))  # Remove duplicates
        sample_indices.sort()  # Sort for consistency
        sample_df = df.iloc[sample_indices].reset_index(drop=True)
        metadata["data_quality"]["notes"].append(f"Showing {len(sample_indices)} representative rows from {len(df)} total")
    else:
        sample_df = df
        metadata["data_quality"]["notes"].append(f"Showing all {len(df)} rows")

    # Convert sample to records
    data_records = []
    for _, row in sample_df.iterrows():
        record = {}
        for col in sample_df.columns:
            val = row[col]
            # Convert NaN/None to null string
            if pd.isna(val):
                record[col] = None
            else:
                record[col] = val
        data_records.append(record)

    return {
        "metadata": metadata,
        "data": data_records
    }


def format_analysis_response(response: str) -> str:
    """Ensure response is properly formatted and add disclaimers if needed."""
    if not response or len(response) < 10:
        return "Unable to generate analysis. Please try again with a different dataset or query."
    return response


def get_insight_chart_data(df: pd.DataFrame) -> dict | None:
    """
    Pure-pandas insight extraction — no LLM call needed.
    Returns top/bottom 5 items by calorie and key stat cards.
    Returns None if the dataset has no recognisable calorie column.
    """
    from utils.helpers import get_column_safely

    cal_col  = get_column_safely(df, ['calorie', 'cals'])
    item_col = get_column_safely(df, ['item', 'name', 'beverage'])
    if not cal_col or not item_col:
        return None

    numeric_df = df[[item_col, cal_col]].dropna()
    top5    = numeric_df.nlargest(5, cal_col)[[item_col, cal_col]].reset_index(drop=True)
    bottom5 = numeric_df.nsmallest(5, cal_col)[[item_col, cal_col]].reset_index(drop=True)

    fat_col     = get_column_safely(df, ['fat'])
    protein_col = get_column_safely(df, ['protein'])

    return {
        "cal_col":   cal_col,
        "item_col":  item_col,
        "top5":      top5,
        "bottom5":   bottom5,
        "avg_cal":   round(numeric_df[cal_col].mean(), 1),
        "max_cal":   numeric_df[cal_col].max(),
        "min_cal":   numeric_df[cal_col].min(),
        "max_item":  numeric_df.loc[numeric_df[cal_col].idxmax(), item_col],
        "min_item":  numeric_df.loc[numeric_df[cal_col].idxmin(), item_col],
        "avg_fat":   round(df[fat_col].mean(), 1)     if fat_col     else None,
        "avg_protein": round(df[protein_col].mean(), 1) if protein_col else None,
    }


def analyze_dataset_context(api_key: str, filename: str, data_preview_string: str, df: pd.DataFrame = None) -> str:
    """
    Analyze what a dataset is about using LLM with improved prompt engineering and structured data.
    Now accepts optional DataFrame for better metadata generation.
    """
    try:
        client = Groq(api_key=api_key)

        # If DataFrame is provided, use structured JSON format
        if df is not None:
            structured_data = format_dataframe_for_llm(df, max_rows=20)
            context_string = json.dumps(structured_data, indent=2, default=str)
        else:
            # Fallback to the string preview if no DataFrame provided
            context_string = data_preview_string

        system_prompt = (
            "You are a senior nutritional data analyst. You will receive structured metadata and sample rows "
            "from a dataset. Produce a detailed, insightful report using the sections below.\n\n"
            "Use **bold** for section headers and bullet points for lists. "
            "Always cite specific item names and exact numbers — never speak in vague generalities.\n\n"
            "**1. Dataset Overview**\n"
            "  What type of dataset is this? How many items? What categories/product lines are present?\n\n"
            "**2. Calorie & Macro Landscape**\n"
            "  - Calorie range (min → max), average, median. Are they tightly clustered or widely spread?\n"
            "  - Average fat, carbs, protein — which macro dominates?\n"
            "  - Name the single highest and lowest calorie item with their exact values.\n\n"
            "**3. Standout Items**\n"
            "  - The most indulgent item (highest combined calories + fat) — name it and explain why.\n"
            "  - The best 'guilt-free' option (low calorie, decent protein) — name it.\n"
            "  - Any surprising outliers that don't fit the typical pattern?\n\n"
            "**4. Hidden Patterns**\n"
            "  - Are there any correlations worth noting (e.g. high sugar items also high in sodium)?\n"
            "  - Are certain product categories consistently healthier or worse than others?\n\n"
            "**5. Practical Takeaways**\n"
            "  Give 3 concrete, actionable tips a consumer could use when ordering from this menu "
            "(e.g. 'Swap X for Y to save Z calories').\n\n"
            "**6. Data Quality Notes**\n"
            "  Missing values, anomalies, or anything that limits the analysis.\n\n"
            "Be direct and opinionated — a good analyst doesn't hedge every sentence."
        )

        user_message = f"Filename: {filename}\n\nDataset Information:\n{context_string}"

        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            model=MODEL_NAME,
            temperature=0.5,  # Increased for analytical depth
        )
        return chat_completion.choices[0].message.content

    except Exception as e:
        return f"⚠️ Error analyzing dataset: {str(e)}. Please check your API key and try again."


def answer_user_query(api_key: str, df: pd.DataFrame, user_query: str, filename: str = "dataset", chat_history: str = "") -> str:
    """
    Answer natural-language questions about a dataset with improved prompts and structured data.
    Now accepts DataFrame directly instead of string representation.
    """
    try:
        client = Groq(api_key=api_key)

        # Format data with intelligent sampling/truncation
        structured_data = format_dataframe_for_llm(df, max_rows=100)
        data_json = json.dumps(structured_data, indent=2, default=str)

        # Build context with metadata about columns and units
        column_info = []
        for col_meta in structured_data["metadata"]["columns"]:
            if col_meta["type"] == "numeric":
                unit_str = f" ({col_meta['unit']})" if col_meta.get("unit") else ""
                column_info.append(f"- {col_meta['name']}: numeric, range {col_meta['min']}-{col_meta['max']}{unit_str}")
            else:
                column_info.append(f"- {col_meta['name']}: categorical ({col_meta['unique_count']} unique values)")

        columns_description = "\n".join(column_info) if column_info else "See data structure below"

        system_prompt = (
            "You are a data analyst answering questions about provided datasets.\n\n"
            "CRITICAL GUIDELINES:\n"
            "1. Answer ONLY using the provided data—never assume, infer, or hallucinate information\n"
            "2. When citing specific items or values, be precise (e.g., 'Iced Caramel Macchiato has 240 calories')\n"
            "3. If the question can't be answered from available data, say so explicitly\n"
            "4. For comparisons, always show the numbers (e.g., 'Drinks average 180 kcal, food averages 340 kcal')\n"
            "5. If data is limited or incomplete, mention that caveat\n"
            "6. Cite specific item names when making claims about individual products\n\n"
            "RESPONSE FORMAT:\n"
            "1. Direct answer in 1-2 sentences\n"
            "2. Supporting evidence with specific items/numbers\n"
            "3. Any caveats or data limitations\n"
            "4. If data doesn't contain the answer, state what information IS available"
        )

        history_section = f"Conversation so far:\n{chat_history}\n\n" if chat_history else ""
        user_message = (
            f"Dataset: {filename}\n\n"
            f"Column Descriptions:\n{columns_description}\n\n"
            f"Data Structure (showing sample/all rows):\n{data_json}\n\n"
            f"{history_section}"
            f"User Question: {user_query}"
        )

        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            model=MODEL_NAME,
            temperature=0.4,  # Increased for analytical insight while staying factual
        )

        return format_analysis_response(chat_completion.choices[0].message.content)

    except Exception as e:
        return f"⚠️ Error processing query: {str(e)}. Please check your API key and try again."
