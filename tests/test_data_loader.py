import pandas as pd
import pytest
from core.data_loader import clean_dataframe


@pytest.fixture
def raw_df():
    """Simulates a raw CSV read with common formatting issues."""
    return pd.DataFrame({
        " Item ": ["Latte", "Mocha", "Espresso"],
        " Calories ": [190, 360, "-"],
        " Fat (g) ": [7.0, 14.0, 0.0],
        " Protein ": [12.0, 13.0, 1.0],
    })


def test_column_names_are_stripped(raw_df):
    cleaned = clean_dataframe(raw_df)
    for col in cleaned.columns:
        assert col == col.strip(), f"Column '{col}' still has leading/trailing spaces"


def test_dash_replaced_with_nan(raw_df):
    """The '-' in Calories for Espresso should be coerced to NaN (row is kept)."""
    cleaned = clean_dataframe(raw_df)
    espresso = cleaned[cleaned["Item"] == "Espresso"]
    assert not espresso.empty
    assert pd.isna(espresso["Calories"].iloc[0])


def test_missing_rows_preserved(raw_df):
    """Rows with NaN are no longer dropped — all 3 rows should remain."""
    cleaned = clean_dataframe(raw_df)
    assert len(cleaned) == 3


def test_numeric_columns_converted(raw_df):
    cleaned = clean_dataframe(raw_df)
    numeric_cols = cleaned.columns.drop("Item")
    for col in numeric_cols:
        assert pd.api.types.is_numeric_dtype(cleaned[col]), f"'{col}' is not numeric"


def test_unnamed_column_renamed():
    df = pd.DataFrame({"Unnamed: 0": ["A", "B"], "Calories": [100.0, 200.0]})
    cleaned = clean_dataframe(df)
    assert "Item" in cleaned.columns
    assert "Unnamed: 0" not in cleaned.columns


def test_valid_rows_have_no_nan(raw_df):
    """Latte and Mocha have no missing values and should be fully intact."""
    cleaned = clean_dataframe(raw_df)
    valid = cleaned[cleaned["Item"].isin(["Latte", "Mocha"])]
    assert valid.isnull().sum().sum() == 0
