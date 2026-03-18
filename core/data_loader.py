import pandas as pd
import os


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Clean a raw DataFrame: fix column names, replace '-' placeholders with NaN, coerce numerics."""
    # Strip hidden spaces from column names
    df.columns = df.columns.str.strip()

    # Rename any 'Unnamed' column (BOM artefact) to 'Item'
    for col in df.columns:
        if 'Unnamed' in col:
            df = df.rename(columns={col: 'Item'})
            break

    # Replace "-" placeholders with NaN
    df = df.replace("-", pd.NA)

    # Coerce all non-item columns to numeric
    cols_to_convert = df.columns.drop('Item') if 'Item' in df.columns else df.columns
    for col in cols_to_convert:
        df[col] = pd.to_numeric(df[col], errors='coerce')

    return df


def load_data(file_obj) -> pd.DataFrame | None:
    """Load and clean a CSV file, handling UTF-8 and UTF-16 encodings."""
    try:
        try:
            df = pd.read_csv(file_obj, encoding='utf-8-sig', sep=None, engine='python')
        except UnicodeDecodeError:
            if hasattr(file_obj, 'seek'):
                file_obj.seek(0)
            df = pd.read_csv(file_obj, encoding='utf-16', sep=None, engine='python')

        return clean_dataframe(df)

    except Exception:
        return None


def process_multiple_files(files) -> dict[str, pd.DataFrame]:
    """Load a list of file paths or Streamlit UploadedFile objects into a dict of clean DataFrames."""
    datasets = {}
    for file in files:
        file_name = file.name if hasattr(file, 'name') else os.path.basename(file)
        clean_df = load_data(file)
        if clean_df is not None:
            datasets[file_name] = clean_df
    return datasets
